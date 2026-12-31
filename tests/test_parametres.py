"""Paramètres : limite de 8 Go par fichier, désactivable, gardée sur le PC et appliquée tout de suite au serveur."""
import io

import pytest

import parametres
from web import creer_app

LOCAL = "http://127.0.0.1:47815"


@pytest.fixture(autouse=True)
def fichier(tmp_path, monkeypatch):
    monkeypatch.setattr(parametres, "FICHIER", tmp_path / "Fily" / "parametres.json")


def test_par_defaut_limite_de_8_go():
    assert parametres.lire_parametres() == parametres.DEFAUT
    assert parametres.limite() == 8 * 1024 ** 3
    assert creer_app().test_client().get("/api/info", base_url=LOCAL).json["limite"] == 8 * 1024 ** 3


def test_fichier_abime_valeurs_par_defaut():
    parametres.FICHIER.parent.mkdir(parents=True)
    parametres.FICHIER.write_text("{pas du json", encoding="utf-8")
    assert parametres.lire_parametres() == parametres.DEFAUT


def test_desactiver_la_limite_est_garde_et_applique():
    app = creer_app()
    client = app.test_client()
    r = client.post("/api/parametres", json={"sans_limite": True, "autre": 1}, base_url=LOCAL)
    assert r.json["sans_limite"] is True and r.json["limite"] is None
    assert app.config["MAX_CONTENT_LENGTH"] is None
    assert creer_app().config["MAX_CONTENT_LENGTH"] is None   # relancé : le choix est gardé
    assert client.get("/api/info", base_url=LOCAL).json["limite"] is None


def test_reglages_video_gardes_et_verifies():
    client = creer_app().test_client()
    r = client.post("/api/parametres", json={"video_codec": "av1", "video_carte": True, "video_qualite": "haute"}, base_url=LOCAL)
    assert (r.json["video_codec"], r.json["video_carte"], r.json["video_qualite"]) == ("av1", True, "haute")
    assert client.post("/api/parametres", json={"video_codec": "divx"}, base_url=LOCAL).status_code == 400
    assert parametres.lire_parametres()["video_codec"] == "av1"


def test_valeur_invalide_refusee():
    r = creer_app().test_client().post("/api/parametres", json={"sans_limite": "oui"}, base_url=LOCAL)
    assert r.status_code == 400 and not parametres.FICHIER.exists()


def test_fichier_trop_gros_message_clair(monkeypatch):
    monkeypatch.setattr(parametres, "LIMITE", 1000)
    client = creer_app().test_client()
    r = client.post("/api/convert", data={"file": (io.BytesIO(b"x" * 5000), "film.mkv"), "target": "mp4"}, base_url=LOCAL)
    assert r.status_code == 413 and "Paramètres" in r.json["error"]


def test_jauge_menager_le_pc(monkeypatch):
    import os
    import sys
    total = os.cpu_count() or 2
    for enregistre, attendu in ((0, max(1, total // 2)), (1, 1), (-5, 1), (total, total), (total * 4, total)):
        monkeypatch.setattr(parametres, "lire_parametres", lambda e=enregistre: {"sans_limite": False, "coeurs": e})
        assert parametres.coeurs() == (attendu if attendu < total else 0)   # 0 : pleine puissance
        assert parametres.priorite() == (0x4000 if sys.platform == "win32" and parametres.coeurs() else 0)


def test_jauge_refuse_un_booleen(tmp_path, monkeypatch):
    monkeypatch.setattr(parametres, "FICHIER", tmp_path / "p.json")
    with pytest.raises(ValueError):
        parametres.ecrire_parametres({"coeurs": True})
    assert parametres.ecrire_parametres({"coeurs": 3})["coeurs"] == 3


@pytest.mark.parametrize("total, jauge, choisi, attendu, maxi", [
    (2, 2, 9, 1, 1), (4, 0, 9, 1, 1), (4, 3, 2, 1, 1), (4, 4, 0, 1, 2), (4, 4, 2, 2, 2),   # peu de cœurs : bloqué à un, ou presque
    (6, 0, 0, 1, 3), (6, 0, 9, 3, 3), (8, 0, 0, 2, 4), (16, 0, 0, 2, 8), (16, 0, 8, 8, 8), (16, 16, 99, 8, 8),
    (16, 1, 8, 1, 1), (16, 3, 8, 3, 3), (16, 0, -4, 1, 8)])   # jamais plus de fichiers que de cœurs permis
def test_fichiers_a_la_fois_selon_le_pc(monkeypatch, total, jauge, choisi, attendu, maxi):
    monkeypatch.setattr("os.cpu_count", lambda: total)
    monkeypatch.setattr(parametres, "lire_parametres", lambda: {"coeurs": jauge, "fichiers": choisi})
    assert (parametres.fichiers(), parametres.fichiers_max()) == (attendu, maxi)


@pytest.mark.skipif("sys.platform != 'win32'")
def test_la_jauge_vaut_pour_tous_les_programmes_ensemble(monkeypatch):
    """Quatre programmes qui tournent à fond, un cœur permis : à eux quatre, ils n'en prennent guère plus d'un."""
    import ctypes
    import subprocess
    import sys
    import time
    monkeypatch.setattr(parametres, "coeurs", lambda: 1)
    procs = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(4)]

    def temps():
        t = [ctypes.c_ulonglong() for _ in range(4)]
        somme = 0
        for p in procs:
            ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(p._handle)), *map(ctypes.byref, t))
            somme += t[2].value + t[3].value
        return somme / 1e7
    try:
        [parametres.brider(p) for p in procs]
        time.sleep(1)
        avant, debut = temps(), time.monotonic()
        time.sleep(2)
        assert (temps() - avant) / (time.monotonic() - debut) < 1.6
    finally:
        [p.kill() for p in procs]


def test_bride_un_vrai_programme(monkeypatch):
    import subprocess
    import sys
    monkeypatch.setattr(parametres, "lire_parametres", lambda: {"sans_limite": False, "coeurs": 1})
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.5)"])
    try:
        parametres.brider(proc)   # plafond posé sans erreur sur un vrai programme
    finally:
        proc.wait()


@pytest.mark.parametrize("contenu", ['{"coeurs": null}', '{"sans_limite": "false"}', '{"video_codec": "divx"}', '[1, 2]'])
def test_valeur_du_mauvais_type_valeur_par_defaut(contenu):
    """Fichier modifié à la main : Fily démarre quand même, avec les valeurs par défaut."""
    parametres.FICHIER.parent.mkdir(parents=True)
    parametres.FICHIER.write_text(contenu, encoding="utf-8")
    assert parametres.lire_parametres() == parametres.DEFAUT
    assert creer_app().test_client().get("/api/info", base_url=LOCAL).status_code == 200


FAVORI = {"nom": "Vinted", "poids": 1.5, "unite": "Mo", "cote": None, "formats": ["jpg"], "reduire": True}


def test_favoris_gardes_meme_apres_un_redemarrage():
    assert [f["nom"] for f in creer_app().test_client().get("/api/parametres", base_url=LOCAL).json["favoris"]] == ["Vidéo pour Discord", "Photo pour un site"]
    assert creer_app().test_client().post("/api/parametres", json={"favoris": [FAVORI]}, base_url=LOCAL).json["favoris"] == [FAVORI]
    assert creer_app().test_client().get("/api/parametres", base_url=LOCAL).json["favoris"] == [FAVORI]
    assert creer_app().test_client().post("/api/parametres", json={"favoris": []}, base_url=LOCAL).json["favoris"] == []   # les exemples aussi se suppriment
    assert parametres.lire_parametres()["favoris"] == []


@pytest.mark.parametrize("favoris", [None, {}, ["x"], [FAVORI] * 2, [FAVORI, {**FAVORI, "nom": "VINTED"}], [{**FAVORI, "nom": " "}], [{**FAVORI, "nom": "a" * 41}],
                                     [{**FAVORI, "poids": 0}], [{**FAVORI, "poids": True}], [{**FAVORI, "poids": float("inf")}], [{**FAVORI, "unite": "Go"}],
                                     [{**FAVORI, "cote": 0}], [{**FAVORI, "formats": []}], [{**FAVORI, "formats": [1]}], [{**FAVORI, "reduire": 1}],
                                     [{**FAVORI, "autre": 1}], [{**FAVORI, "nom": str(i)} for i in range(21)]])
def test_favoris_invalides_refuses(favoris):
    with pytest.raises(ValueError):
        parametres.ecrire_parametres({"favoris": favoris})
    assert not parametres.FICHIER.exists()
