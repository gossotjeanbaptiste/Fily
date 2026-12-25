"""Tests de Fily : une conversion réelle par famille, et la protection « local uniquement » du serveur."""
import io
from pathlib import Path
import sys
import json
import math
import struct
import time
import wave

import pytest
from PIL import Image

from conversion import ErreurConversion, convertir as convert
from conversion.media import ffmpeg_exe
from formats import cibles as targets
from web import creer_app as create_app


def test_targets():
    assert "png" not in targets("png") and "jpg" in targets("png")
    assert "jpg" not in targets("jpeg")
    assert "mp3" in targets("mov") and "gif" in targets("mp4")
    assert targets("exe") == []


def test_image_transparente_vers_jpg_et_ico(tmp_path):
    src = tmp_path / "logo.png"
    Image.new("RGBA", (300, 200), (255, 0, 0, 0)).save(src)
    jpg = convert(src, "jpg", tmp_path)
    assert Image.open(jpg).getpixel((10, 10)) == (255, 255, 255)  # transparence -> blanc
    assert Image.open(convert(src, "ico", tmp_path)).format == "ICO"
    assert convert(src, "pdf", tmp_path).read_bytes().startswith(b"%PDF")


@pytest.mark.parametrize("compression", ["DXT1", "DXT3", "DXT5", None])   # None : texture non compressée
def test_texture_dds_vers_images(tmp_path, compression):
    src = tmp_path / "mur_diffuse.dds"
    Image.new("RGBA", (64, 32), (200, 40, 90, 255)).save(src, **({"pixel_format": compression} if compression else {}))
    assert "dds" not in targets("dds") and {"png", "jpg", "webp"} <= set(targets("dds"))
    png = Image.open(convert(src, "png", tmp_path))
    assert png.size == (64, 32) and all(abs(a - b) <= 8 for a, b in zip(png.convert("RGB").getpixel((5, 5)), (200, 40, 90)))
    assert Image.open(convert(src, "jpg", tmp_path)).mode == "RGB"


def test_donnees_csv_point_virgule_json_xlsx(tmp_path):
    src = tmp_path / "facture.csv"
    src.write_text("nom;montant\nCafé;3,50\nThé;2,80\n", encoding="cp1252")
    rows = json.loads(convert(src, "json", tmp_path).read_text(encoding="utf-8"))
    assert rows == [{"nom": "Café", "montant": "3,50"}, {"nom": "Thé", "montant": "2,80"}]
    xlsx = convert(tmp_path / "facture.json", "xlsx", tmp_path)
    back = convert(xlsx, "csv", tmp_path / "..")
    assert "Café" in back.read_text(encoding="utf-8-sig")


def test_json_invalide(tmp_path):
    src = tmp_path / "x.json"
    src.write_text("[1, 2]")
    with pytest.raises(ErreurConversion):
        convert(src, "csv", tmp_path)


@pytest.mark.skipif(not ffmpeg_exe(), reason="ffmpeg absent")
def test_audio_wav_vers_mp3(tmp_path):
    src = tmp_path / "bip.wav"
    with wave.open(str(src), "wb") as w:
        w.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 8))) for i in range(8000)))
    steps = []
    assert convert(src, "mp3", tmp_path, steps.append).stat().st_size > 1000
    assert steps[-1] == 1.0 and all(0 <= s <= 1 for s in steps)  # progression réelle, de 0 à 100 %


def test_serveur_convertit_et_refuse_les_autres_sites(tmp_path):
    client = create_app().test_client()
    local = "http://127.0.0.1:47815"
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(buf, "PNG")
    buf.seek(0)
    jid = client.post("/api/convert", data={"file": (buf, "été.png"), "target": "webp"}, base_url=local).json["id"]
    for _ in range(100):  # la conversion tourne en arrière-plan
        job = client.get(f"/api/job/{jid}", base_url=local).json
        if job["status"] != "working":
            break
        time.sleep(0.05)
    assert job["status"] == "done" and job["name"] == "été.webp" and job["progress"] == 1.0
    assert client.get(f"/api/download/{jid}", base_url=local).data[:4] == b"RIFF"
    assert client.get("/", base_url="http://evil.example").status_code == 403
    assert client.post("/api/quit", headers={"Origin": "http://evil.example"}, base_url="http://127.0.0.1:47815").status_code == 403



def test_page_et_textes_des_licences():
    client = create_app().test_client()
    r = client.get("/licences/", base_url="http://127.0.0.1:47815")
    page = r.get_data(as_text=True)
    assert r.status_code == 200 and r.mimetype == "text/html"
    assert "ffmpeg" in page and "PolyForm Noncommercial" in page and 'data-fichiers="programmes/ffmpeg-GPL-3.0.txt|' in page
    assert client.get("/licences/programmes/ffmpeg-GPL-3.0.txt", base_url="http://127.0.0.1:47815").status_code == 200
    assert client.get("/licences/../src/version.py", base_url="http://127.0.0.1:47815").status_code == 404


def test_fichier_retire_de_la_liste_efface(tmp_path):
    import web
    app = create_app()
    client = app.test_client()
    src = tmp_path / "photo.png"
    Image.new("RGB", (20, 10), "red").save(src)
    jid = client.post("/api/convert", data={"file": (io.BytesIO(src.read_bytes()), "photo.png"), "target": "jpg"},
                      base_url="http://127.0.0.1:47815").json["id"]
    for _ in range(100):
        if web.TACHES[jid]["status"] != "working":
            break
        time.sleep(0.05)
    assert (web.TRAVAIL / jid).is_dir()
    assert client.delete(f"/api/job/{jid}", base_url="http://127.0.0.1:47815").status_code == 204
    assert not (web.TRAVAIL / jid).exists() and jid not in web.TACHES
    assert client.delete("/api/job/inconnu", base_url="http://127.0.0.1:47815").status_code == 404


def test_restes_d_un_fily_ferme_brutalement(tmp_path):
    import os
    import sys
    import web
    if sys.platform != "win32":
        pytest.skip("le verrou repose sur Windows, qui refuse d'effacer un fichier ouvert")
    ferme = tmp_path / "fily-ferme"; (ferme / "abc").mkdir(parents=True); (ferme / ".verrou").write_text("")
    ouvert = tmp_path / "fily-ouvert"; ouvert.mkdir(); verrou = open(ouvert / ".verrou", "w")
    ancien = tmp_path / "fily-ancien"; ancien.mkdir(); os.utime(ancien, (0, 0))   # version d'avant, sans verrou
    recent = tmp_path / "fily-recent"; recent.mkdir()
    try:
        web._nettoyer_anciens(tmp_path)
    finally:
        verrou.close()
    assert not ferme.exists() and not ancien.exists() and ouvert.exists() and recent.exists()


def test_travaux_retrouves_apres_fermeture_de_l_onglet(tmp_path):
    import web
    app = create_app()
    client = app.test_client()
    src = tmp_path / "photo.png"
    Image.new("RGB", (20, 10), "red").save(src)
    jid = client.post("/api/convert", data={"file": (io.BytesIO(src.read_bytes()), "photo.png"), "target": "jpg"},
                      base_url="http://127.0.0.1:47815").json["id"]
    for _ in range(100):
        if web.TACHES[jid]["status"] != "working":
            break
        time.sleep(0.05)
    t = next(t for t in client.get("/api/jobs", base_url="http://127.0.0.1:47815").json if t["id"] == jid)
    assert t["page"] == "convertir" and t["source"] == "photo.png" and t["cible"] == "jpg" and t["status"] == "done"
    assert "out" not in t   # chemin interne jamais envoyé


def test_file_d_attente_du_serveur(monkeypatch):
    import threading
    import parametres
    import web
    monkeypatch.setattr(parametres, "coeurs", lambda: 1)   # jauge bridée : un travail à la fois
    en_cours, maxi, verrou = [0], [0], threading.Lock()

    def travail():
        with web._tour({}):
            with verrou:
                en_cours[0] += 1
                maxi[0] = max(maxi[0], en_cours[0])
            time.sleep(0.05)
            with verrou:
                en_cours[0] -= 1
    fils = [threading.Thread(target=travail) for _ in range(4)]
    [f.start() for f in fils]
    [f.join() for f in fils]
    assert maxi[0] == 1 and web.ACTIFS == 0


def test_file_dans_l_ordre_avec_sa_place_et_sa_pause(monkeypatch):
    import threading
    import parametres
    import web
    monkeypatch.setattr(parametres, "coeurs", lambda: 1)
    monkeypatch.setattr(web, "PAUSE", False)   # remis à sa valeur après le test
    client = create_app().test_client()
    assert client.post("/api/file", json={"pause": "oui"}, base_url="http://127.0.0.1:47815").status_code == 400
    assert client.post("/api/file", json={"pause": True}, base_url="http://127.0.0.1:47815").json == {"pause": True}
    taches, ordre = [{} for _ in range(3)], []

    def travail(i):
        with web._tour(taches[i]):
            ordre.append(i)
            time.sleep(0.05)
    fils = []
    for i in range(3):
        fils.append(threading.Thread(target=travail, args=(i,)))
        fils[-1].start()
        time.sleep(0.05)   # arrivées dans l'ordre 0, 1, 2
    time.sleep(0.1)
    assert not ordre and [t["attente"] for t in taches] == [1, 2, 3]   # en pause : rien ne démarre
    assert client.get("/api/file", base_url="http://127.0.0.1:47815").json == {"pause": True}
    client.post("/api/file", json={"pause": False}, base_url="http://127.0.0.1:47815")
    [f.join(timeout=5) for f in fils]
    assert ordre == [0, 1, 2] and not any(t["attente"] for t in taches) and web.ACTIFS == 0 and not web.FILE


def test_notification_seulement_sans_onglet(monkeypatch):
    import web
    lances = []
    monkeypatch.setattr(web._prevenir_fin.__globals__["subprocess"], "Popen", lambda *a, **k: lances.append(k["env"]))
    monkeypatch.setattr(web, "VU", time.time())
    web._prevenir_fin({"status": "done", "name": "film.mp4", "debut": 0})        # un onglet suit : il prévient lui-même
    monkeypatch.setattr(web, "VU", 0.0)
    web._prevenir_fin({"status": "done", "name": "court.mp4", "debut": time.time()})   # travail court : rien
    web._prevenir_fin({"status": "done", "name": "film.mp4", "debut": 0, "page": "lien"})
    assert (len(lances) == 1 and lances[0]["FILY_NOM"] == "film.mp4") if sys.platform == "win32" else not lances


def _convertir_png(client, nom, cible="jpg"):
    import web
    buf = io.BytesIO()
    Image.new("RGB", (20, 10), "red").save(buf, "PNG")
    buf.seek(0)
    r = client.post("/api/convert", data={"file": (buf, nom), "target": cible}, base_url="http://127.0.0.1:47815")
    if r.status_code != 200:
        return r
    jid = r.json["id"]
    for _ in range(100):
        if web.TACHES[jid]["status"] != "working":
            break
        time.sleep(0.05)
    return jid


def test_zip_sur_le_disque_sans_recompresser_puis_efface():
    import web
    import zipfile
    client = create_app().test_client()
    ids = [_convertir_png(client, "photo.png"), _convertir_png(client, "photo.png")]
    r = client.post("/api/zip", data={"ids": ids + ["inconnu"], "jeton": "abc"}, base_url="http://127.0.0.1:47815")   # formulaire de la page
    assert "fily-zip=abc" in r.headers["Set-Cookie"]   # la page débloque son bouton
    z = zipfile.ZipFile(io.BytesIO(r.data))
    assert z.namelist() == ["photo.jpg", "photo (2).jpg"]   # même nom : le second est renommé
    assert {i.compress_type for i in z.infolist()} == {zipfile.ZIP_STORED}   # rangé tel quel, pas recompressé
    r.close()
    assert not list(web.TRAVAIL.glob("*.zip"))   # effacé une fois envoyé
    assert client.post("/api/zip", json={"ids": ["inconnu"]}, base_url="http://127.0.0.1:47815").status_code == 400


def test_ligne_retiree_pendant_la_conversion(tmp_path):
    import web
    from web import routes
    client = create_app().test_client()
    jid, dossier = "encours", web.TRAVAIL / "encours"
    dossier.mkdir()
    source = dossier / "photo.png"
    Image.new("RGB", (20, 10), "red").save(source)
    tache = web.TACHES[jid] = {"status": "working", "name": "photo.jpg"}
    assert client.delete(f"/api/job/{jid}", base_url="http://127.0.0.1:47815").status_code == 204
    assert dossier.is_dir() and tache["abandon"]   # encore utilisé : effacé à la fin du travail
    routes._executer(tache, source, "jpg", dossier)
    assert not dossier.exists() and jid not in web.TACHES


def test_croix_arrete_la_conversion_et_libere_la_file(tmp_path):
    """Retiré pendant la conversion : ffmpeg s'arrête tout de suite et sa place dans la file se libère."""
    import subprocess
    import web
    video = tmp_path / "longue.avi"
    subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=900",
                    "-c:v", "libx264", "-preset", "ultrafast", str(video)], check=True)
    client = create_app().test_client()
    jid = client.post("/api/convert", data={"file": (io.BytesIO(video.read_bytes()), "longue.avi"), "target": "webm"},
                      base_url="http://127.0.0.1:47815").json["id"]
    for _ in range(200):
        if web.TACHES[jid].get("progress"):
            break
        time.sleep(0.05)
    assert web.TACHES[jid]["status"] == "working"   # bien en pleine conversion
    client.delete(f"/api/job/{jid}", base_url="http://127.0.0.1:47815")
    for _ in range(60):
        if not (web.TRAVAIL / jid).exists():
            break
        time.sleep(0.05)
    assert not (web.TRAVAIL / jid).exists() and web.ACTIFS == 0


def test_croix_sort_de_la_file_d_attente(monkeypatch):
    """Retiré pendant qu'il attend son tour : il n'est jamais converti."""
    import threading
    import parametres
    import web
    monkeypatch.setattr(parametres, "coeurs", lambda: 1)
    monkeypatch.setattr(web, "ACTIFS", 1)   # la place est prise par un autre travail
    client = create_app().test_client()
    tache = web.TACHES["attend"] = {"status": "working"}
    passe = []

    def attendre():
        try:
            with web._tour(tache):
                passe.append(True)
        except ErreurConversion:
            pass
    fil = threading.Thread(target=attendre)
    fil.start()
    time.sleep(0.1)
    client.delete("/api/job/attend", base_url="http://127.0.0.1:47815")
    fil.join(timeout=2)
    assert not fil.is_alive() and not passe and web.ACTIFS == 1


def test_gros_envoi_deplace_et_jamais_laisse(monkeypatch):
    import web
    monkeypatch.setitem(web._Requete._get_file_stream.__globals__, "SEUIL", 0)   # tout envoi passe par le disque
    client = create_app().test_client()
    jid = _convertir_png(client, "photo.png")
    assert web.TACHES[jid]["status"] == "done"
    assert _convertir_png(client, "photo.png", cible="mp3").status_code == 422   # refusé : rien ne doit rester
    assert not list(web.TRAVAIL.glob("envoi-*"))


def test_envoi_coupe_en_route_efface():
    """Onglet fermé pendant l'envoi : le fichier à moitié reçu (encore ouvert) ne reste pas dans le dossier."""
    import web
    from flask import request
    app = create_app()
    with app.test_request_context(base_url="http://127.0.0.1:47815"):
        flux = request._get_file_stream(None, None, "film.mkv")   # taille inconnue : écrit sur le disque
        flux.write(b"debut de video")
        request.close()
    assert not list(web.TRAVAIL.glob("envoi-*"))


def test_zip_rate_ne_laisse_rien():
    """Fichier converti effacé entre-temps : erreur, mais aucun .zip à moitié écrit ne reste dans le dossier."""
    import web
    app = create_app()
    app.testing = False   # erreur 500 au lieu de l'exception remontée au test
    client = app.test_client()
    ids = [_convertir_png(client, "photo.png"), _convertir_png(client, "autre.png")]
    web.TACHES[ids[1]]["out"].unlink()
    assert client.post("/api/zip", data={"ids": ids}, base_url="http://127.0.0.1:47815").status_code == 500
    assert not list(web.TRAVAIL.glob("*.zip"))


def test_accueil_assemble_toutes_les_pages():
    """index.html insère les huit pages de templates/pages/ : toutes présentes, aucune balise Jinja laissée."""
    page = create_app().test_client().get("/", base_url="http://127.0.0.1:47815").get_data(as_text=True)
    for nom in ("convertir", "detourer", "alleger", "telecharger", "unreal", "identifier", "parametres", "compression", "faq"):
        assert f'data-page="{nom}"' in page
    assert "{%" not in page


@pytest.mark.skipif(sys.platform != "win32", reason="verrou nommé de Windows")
def test_second_fily_voit_le_premier_avant_son_port():
    """Un Fily qui télécharge sa mise à jour n'a pas encore ouvert son port : un second lancement le voit quand même
    à son verrou Windows, et ne télécharge pas une seconde fois. Le verrou part avec le processus."""
    import subprocess
    # verrou et port à part : un vrai Fily ouvert sur ce PC ne fausse pas le test
    code = ("import sys; sys.path.insert(0, 'src'); import fily; fily.NOM_VERROU = 'Local\\Fily-essai'; "
            "fily.PORT = 1; print(fily.deja_lancee())")
    racine = Path(__file__).resolve().parent.parent
    lancer = lambda: subprocess.run([sys.executable, "-c", code], cwd=racine, capture_output=True, text=True).stdout.strip()   # noqa: E731
    premier = subprocess.Popen([sys.executable, "-c", code + "; sys.stdout.flush(); input()"], cwd=racine,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert premier.stdout.readline().strip() == "False"
        assert lancer() == "True"
    finally:
        premier.communicate("\n", timeout=10)
    assert lancer() == "False"


def test_ods_colonne_sans_titre_gardee(tmp_path):
    """Une remarque écrite à droite du tableau, sans titre au-dessus, n'est pas perdue."""
    import fichiers_essai
    (tmp_path / "villes.ods").write_bytes(fichiers_essai.ods([["ville", "prix"], ["Nancy", 3, "à revoir"], ["Metz", 4]]))
    lignes = json.loads(convert(tmp_path / "villes.ods", "json", tmp_path).read_text(encoding="utf-8"))
    assert lignes[0] == {"ville": "Nancy", "prix": 3, "colonne_3": "à revoir"} and lignes[1]["ville"] == "Metz"


@pytest.mark.skipif(not ffmpeg_exe(), reason="ffmpeg absent")
def test_quitter_arrete_la_conversion_en_cours(tmp_path, monkeypatch):
    """Sans cela, ffmpeg continuait tout seul après la fermeture de Fily et gardait ses fichiers."""
    import subprocess
    import threading
    import web
    from web import routes
    monkeypatch.setattr(web, "TACHES", {})
    dossier = tmp_path / "travail"
    dossier.mkdir()
    source = dossier / "film.avi"
    subprocess.run([ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=60", "-c:v",
                    "mpeg4", str(source)], check=True)
    tache = web.TACHES["travail"] = {"status": "working", "progress": None, "name": "film.webm", "debut": time.time()}
    fil = threading.Thread(target=routes._executer, args=(tache, source, "webm", dossier))
    fil.start()
    while not tache["progress"]:
        assert fil.is_alive()
        time.sleep(0.05)
    debut = time.monotonic()
    web._arreter_travaux()
    assert web.ACTIFS == 0 and time.monotonic() - debut < 3 and tache["status"] == "error"
    fil.join(5)
    assert not dossier.exists()   # Windows refuse d'effacer un fichier que ffmpeg tiendrait encore
