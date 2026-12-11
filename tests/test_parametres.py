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
    assert parametres.lire_parametres() == {"sans_limite": False}
    assert parametres.limite() == 8 * 1024 ** 3
    assert creer_app().test_client().get("/api/info", base_url=LOCAL).json["limite"] == 8 * 1024 ** 3


def test_fichier_abime_valeurs_par_defaut():
    parametres.FICHIER.parent.mkdir(parents=True)
    parametres.FICHIER.write_text("{pas du json", encoding="utf-8")
    assert parametres.lire_parametres() == {"sans_limite": False}


def test_desactiver_la_limite_est_garde_et_applique():
    app = creer_app()
    client = app.test_client()
    r = client.post("/api/parametres", json={"sans_limite": True, "autre": 1}, base_url=LOCAL)
    assert r.json == {"sans_limite": True, "limite": None}
    assert app.config["MAX_CONTENT_LENGTH"] is None
    assert creer_app().config["MAX_CONTENT_LENGTH"] is None   # relancé : le choix est gardé
    assert client.get("/api/info", base_url=LOCAL).json["limite"] is None


def test_valeur_invalide_refusee():
    r = creer_app().test_client().post("/api/parametres", json={"sans_limite": "oui"}, base_url=LOCAL)
    assert r.status_code == 400 and not parametres.FICHIER.exists()


def test_fichier_trop_gros_message_clair(monkeypatch):
    monkeypatch.setattr(parametres, "LIMITE", 1000)
    client = creer_app().test_client()
    r = client.post("/api/convert", data={"file": (io.BytesIO(b"x" * 5000), "film.mkv"), "target": "mp4"}, base_url=LOCAL)
    assert r.status_code == 413 and "Paramètres" in r.json["error"]
