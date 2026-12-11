"""Assets Unreal : détection, appel de fily-unreal (remplacé, sauf un test avec le vrai exe), route de conversion."""
import io
import time
from pathlib import Path

import pytest

import conversion
import detection
import formats
from conversion import unreal
from web import creer_app

LOCAL = "http://127.0.0.1:47815"
DONNEES = Path(__file__).parent / "donnees" / "unreal"
ASSET = b"\xc1\x83\x2a\x9e" + b"\x00" * 200


def _detecter(contenu, nom):
    return detection.detecter(contenu[:detection.TAILLE], contenu[-detection.TAILLE:], nom)


def test_detection_et_cibles():
    assert _detecter(ASSET, "T_Herbe.uasset") == "uasset" and _detecter(ASSET, "Carte.umap") == "uasset"
    assert formats.famille("uasset") == "unreal" and formats.cibles("uasset") == ["auto"]
    assert formats.cibles("umap") == ["auto"]


@pytest.fixture
def outil(monkeypatch):
    """fily-unreal remplacé : note ses arguments et écrit les fichiers demandés dans le dossier de sortie."""
    appels, reponse = [], {"type": "texture", "noms": ["T_Herbe.png"]}

    def faux(arguments):
        appels.append(arguments)
        if "erreur" in reponse:
            return {"erreur": reponse["erreur"]}
        sortie = Path(arguments[2]) / "Jeu" / "Content"
        sortie.mkdir(parents=True, exist_ok=True)
        for nom in reponse["noms"]:
            (sortie / nom).write_bytes(b"donnees")
        return {"type": reponse["type"], "fichiers": [str(sortie / n) for n in reponse["noms"]]}

    monkeypatch.setattr(unreal, "lancer_outil", faux)
    return appels, reponse


def test_un_fichier_renomme_comme_l_asset(tmp_path, outil):
    appels, _ = outil
    src = tmp_path / "T_Herbe.uasset"
    src.write_bytes(ASSET)
    sortie = conversion.convertir(src, "auto", tmp_path, jeu="GAME_UE5_3", usmap=tmp_path / "jeu.usmap")
    assert sortie == tmp_path / "T_Herbe.png" and sortie.read_bytes() == b"donnees"
    assert appels[0][:2] == [str(tmp_path), "T_Herbe.uasset"]
    assert appels[0][3:] == ["--jeu", "GAME_UE5_3", "--usmap", str(tmp_path / "jeu.usmap")]
    assert not (tmp_path / "export").exists()


def test_plusieurs_fichiers_dans_un_zip_et_erreur(tmp_path, outil):
    _, reponse = outil
    src = tmp_path / "T_Tableau.uasset"
    src.write_bytes(ASSET)
    reponse["noms"] = ["T_Tableau_0.png", "T_Tableau_1.png"]
    assert conversion.convertir(src, "auto", tmp_path).name == "T_Tableau-fichiers.zip"
    reponse["erreur"] = "Cet asset a besoin du fichier .usmap du jeu."
    with pytest.raises(conversion.ErreurConversion, match="usmap"):
        conversion.convertir(src, "auto", tmp_path)


def test_outil_absent(monkeypatch):
    monkeypatch.setattr(unreal, "fily_unreal_exe", lambda: None)
    with pytest.raises(conversion.ErreurConversion, match="pas installée"):
        unreal.lancer_outil(["x"])


def _attendre(client, jid):
    for _ in range(200):
        t = client.get(f"/api/job/{jid}", base_url=LOCAL).json
        if t["status"] != "working":
            return t
        time.sleep(0.05)


def _poster(client, **extra):
    data = {"file": (io.BytesIO(ASSET), "T_Herbe.uasset"), "target": "auto", **extra}
    return client.post("/api/convert", data=data, base_url=LOCAL)


def test_route_morceaux_usmap_et_version(outil):
    appels, _ = outil
    client = creer_app().test_client()
    r = _poster(client, compagnons=[(io.BytesIO(b"x"), "T_Herbe.uexp"), (io.BytesIO(b"y"), "T_Herbe.ubulk")],
                usmap=(io.BytesIO(b"\xc4\x30reste"), "Jeu.usmap"), jeu="GAME_UE5_4")
    assert r.status_code == 200
    tache = _attendre(client, r.json["id"])
    assert tache["status"] == "done" and tache["name"] == "T_Herbe.png"
    dossier = Path(appels[0][0])
    assert {p.name for p in dossier.iterdir()} >= {"T_Herbe.uexp", "T_Herbe.ubulk", "jeu.usmap"}
    assert appels[0][3:5] == ["--jeu", "GAME_UE5_4"]


@pytest.mark.parametrize("extra,message", [
    ({"compagnons": (io.BytesIO(b"x"), "virus.exe")}, "non pris en charge"),
    ({"usmap": (io.BytesIO(b"pas un usmap"), "Jeu.usmap")}, "pas un .usmap"),
    ({"jeu": "GAME_UE5_4; del *"}, "inconnue"),
])
def test_route_refuse(outil, extra, message):
    r = _poster(creer_app().test_client(), **extra)
    assert r.status_code == 422 and message in r.json["error"]


@pytest.mark.skipif(unreal.fily_unreal_exe() is None, reason="fily-unreal.exe non compilé (build/fily-unreal)")
def test_vrai_fily_unreal_texture(tmp_path):
    for f in DONNEES.glob("T_BC6H.*"):
        (tmp_path / f.name).write_bytes(f.read_bytes())
    png = conversion.convertir(tmp_path / "T_BC6H.uasset", "auto", tmp_path, jeu="GAME_UE5_8")
    from PIL import Image
    assert png.name == "T_BC6H.png" and Image.open(png).size == (64, 64)
    (tmp_path / "T_BC6H.uexp").unlink()
    with pytest.raises(conversion.ErreurConversion, match="uexp"):
        conversion.convertir(tmp_path / "T_BC6H.uasset", "auto", tmp_path, jeu="GAME_UE5_8")


def test_page_unreal_dans_l_interface():
    client = creer_app().test_client()
    html = client.get("/", base_url=LOCAL).get_data(as_text=True)
    assert 'data-page="unreal"' in html and 'href="#unreal"' in html and 'value="GAME_UE5_4" selected' in html
    assert 'src="/static/unreal.js"' in html and client.get("/static/unreal.js", base_url=LOCAL).status_code == 200
    assert "—" not in html and "·" not in html


def test_info_dit_si_la_partie_unreal_est_installee(monkeypatch):
    client = creer_app().test_client()
    monkeypatch.setattr(unreal, "fily_unreal_exe", lambda: None)
    assert client.get("/api/info", base_url=LOCAL).json["unreal"] is False
    monkeypatch.setattr(unreal, "fily_unreal_exe", lambda: Path("fily-unreal.exe"))
    assert client.get("/api/info", base_url=LOCAL).json["unreal"] is True
