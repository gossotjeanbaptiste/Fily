"""Icône près de l'horloge : pystray simulé, aucune icône réelle affichée."""
import sys
import types

import pytest

import fily
import icone_tache


@pytest.fixture
def faux_pystray(monkeypatch):
    vu = {"ordre": []}

    class MenuItem:
        def __init__(self, texte, action, default=False):
            self.texte, self.action, self.default = texte, action, default

    class Icon:
        def __init__(self, nom, image, titre, menu):
            vu.update(nom=nom, titre=titre, menu=menu, taille=image.size)
            self.visible = True

        def run(self):
            vu["ordre"].append("lancée")

        def stop(self):
            vu["ordre"].append(f"arrêtée, visible={self.visible}")

    mod = types.ModuleType("pystray")
    mod.Menu, mod.MenuItem, mod.Icon = (lambda *items: list(items)), MenuItem, Icon
    monkeypatch.setitem(sys.modules, "pystray", mod)
    monkeypatch.setattr(icone_tache.threading, "Thread", lambda target, daemon: types.SimpleNamespace(start=target))
    yield vu
    icone_tache.ICONE["objet"] = None


def test_menu_ouvrir_et_quitter(faux_pystray, monkeypatch):
    ouverts, fermes = [], []
    monkeypatch.setattr(icone_tache.webbrowser, "open", ouverts.append)
    monkeypatch.setattr(icone_tache.os, "_exit", fermes.append)
    monkeypatch.setattr(icone_tache, "atexit", types.SimpleNamespace(_run_exitfuncs=lambda: fermes.append("nettoyage")))

    icone_tache.demarrer(fily.URL, fily.WEB / "static" / "img" / "favicon.ico")
    ouvrir, quitter = faux_pystray["menu"]
    assert (faux_pystray["titre"], ouvrir.texte(ouvrir), quitter.texte(quitter)) == ("Fily", "Ouvrir Fily", "Quitter Fily")
    assert ouvrir.default and faux_pystray["ordre"] == ["lancée"]

    ouvrir.action()
    assert ouverts == [fily.URL]

    quitter.action()
    assert faux_pystray["ordre"][-1] == "arrêtée, visible=False" and fermes == ["nettoyage", 0]
    assert icone_tache.ICONE["objet"] is None


def test_sans_pystray_fily_demarre_quand_meme(monkeypatch):
    monkeypatch.setitem(sys.modules, "pystray", None)   # import pystray -> ImportError
    assert icone_tache.demarrer(fily.URL, fily.WEB / "static" / "img" / "favicon.ico") is None
    icone_tache.arreter()   # rien à retirer : pas d'erreur


def test_bouton_quitter_retire_l_icone(monkeypatch):
    import web
    appels = []
    monkeypatch.setattr(icone_tache, "quitter", lambda: appels.append("quitter"))
    monkeypatch.setattr("threading.Timer", lambda d, f: types.SimpleNamespace(start=f))
    reponse = web.creer_app().test_client().post("/api/quit")
    assert reponse.json == {"ok": True} and appels == ["quitter"]
