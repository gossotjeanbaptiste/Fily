"""Fenêtre de Fily : pywebview simulé, aucune fenêtre réelle ouverte."""
import types

import pytest

import fenetre
import fily
import icone_tache
import web

LOCAL = "http://127.0.0.1:47815"


@pytest.fixture
def ouverte(monkeypatch):
    montres = []
    monkeypatch.setitem(fenetre.ETAT, "fenetre", types.SimpleNamespace(show=lambda: montres.append("montrée")))
    monkeypatch.setitem(fenetre.ETAT, "poignee", 1)   # poignée qui n'existe pas : Windows l'ignore
    monkeypatch.setattr(fenetre, "PRETE", types.SimpleNamespace(wait=lambda delai: True))
    return montres


@pytest.mark.parametrize("raison, icone, cachee", [("UserClosing", object(), True), ("UserClosing", None, False), ("WindowsShutDown", object(), False)])
def test_la_croix_cache_la_fenetre_sans_bloquer_l_arret_de_windows(monkeypatch, raison, icone, cachee):
    monkeypatch.setitem(icone_tache.ICONE, "objet", icone)
    actes, evenement = [], types.SimpleNamespace(CloseReason=raison, Cancel=False)
    fenetre._fermer(types.SimpleNamespace(Hide=lambda: actes.append("cachée")), evenement)
    assert evenement.Cancel is cachee and bool(actes) is cachee


@pytest.mark.skipif("sys.platform != 'win32'")
def test_relancer_fily_rappelle_la_fenetre(ouverte):
    client = web.creer_app().test_client()
    assert client.post("/api/montrer", base_url=LOCAL).json == {"ok": True} and ouverte == ["montrée"]
    assert client.post("/api/montrer", base_url=LOCAL, headers={"Origin": "http://ailleurs.example"}).status_code == 403


def test_sans_fenetre_c_est_le_navigateur(monkeypatch):
    ouverts = []
    assert web.creer_app().test_client().post("/api/montrer", base_url=LOCAL).json == {"ok": False}
    monkeypatch.setattr(fily, "deja_lancee", lambda: True)
    monkeypatch.setattr(fenetre, "rappeler", lambda: False)
    monkeypatch.setattr("webbrowser.open", ouverts.append)
    assert fily.main() == 0 and ouverts == [fily.URL]


@pytest.mark.skipif("sys.platform != 'win32'")
def test_notification_quand_on_ne_regarde_pas_la_fenetre(ouverte, monkeypatch):
    lances = []
    monkeypatch.setattr(web._prevenir_fin.__globals__["subprocess"], "Popen", lambda *a, **k: lances.append(k["env"]["FILY_LANCER"]))
    for vue in (True, False):
        monkeypatch.setattr(fenetre, "devant", lambda: vue)
        web._prevenir_fin({"status": "done", "name": "film.mp4", "debut": 0})
    assert len(lances) == 1 and "fily.py" in lances[0]


def test_page_sans_interrupteur_de_notification_dans_la_fenetre(ouverte):
    client = web.creer_app().test_client()
    dans_la_fenetre = client.get("/", base_url=LOCAL).text
    fenetre.ETAT["fenetre"] = None
    assert ('id="notifier"' in dans_la_fenetre, 'id="notifier"' in client.get("/", base_url=LOCAL).text) == (False, True)


def test_moteur_qui_ne_demarre_pas_navigateur(monkeypatch):
    actes = []
    monkeypatch.setitem(fenetre.ETAT, "fenetre", types.SimpleNamespace(hide=lambda: actes.append("cachée")))
    monkeypatch.setattr("webbrowser.open", actes.append)
    fenetre._moteur_absent("http://page")
    assert actes == ["cachée", "http://page"] and fenetre.ETAT["fenetre"] is None and not fenetre.montrer()
