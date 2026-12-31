"""Lancement de Fily : la page s'ouvre sans attente fixe, mais jamais avant que le serveur réponde."""
import socket
import threading
import time
import urllib.request

import pytest

import fenetre
import fily
import icone_tache
import mise_a_jour
import telechargement


def test_la_page_ouverte_au_lancement_repond_deja(monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    recu, fini = [], threading.Event()

    def navigateur(url):
        try:
            recu.append(urllib.request.urlopen(url, timeout=20).status)
        finally:
            fini.set()
    monkeypatch.setattr(fily, "PORT", port)
    monkeypatch.setattr(fily, "URL", f"http://127.0.0.1:{port}/")
    monkeypatch.setattr(fily, "deja_lancee", lambda: False)
    monkeypatch.setattr(fily, "_ouvrir_journal", lambda: None)
    monkeypatch.setattr(icone_tache, "demarrer", lambda *a: None)
    monkeypatch.setattr(mise_a_jour, "au_demarrage", lambda: False)
    monkeypatch.setattr(telechargement, "mettre_a_jour_outil", lambda: None)
    monkeypatch.setattr(fenetre, "preparer", lambda url: False)   # sans WebView2 : navigateur
    monkeypatch.setattr("webbrowser.open", navigateur)
    threading.Thread(target=fily.main, daemon=True).start()
    assert fini.wait(30) and recu == [200]


@pytest.mark.parametrize("ouvert", [True, False])
def test_savoir_si_fily_tourne_deja_est_immediat(monkeypatch, ouvert):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        if ouvert:
            s.listen()
        monkeypatch.setattr(fily, "PORT", s.getsockname()[1])
        monkeypatch.setitem(fily.VERROU, "poignee", 1)   # verrou Windows déjà pris par nous : seul le port compte
        debut = time.monotonic()
        assert fily.deja_lancee() is ouvert
        assert time.monotonic() - debut < 1
