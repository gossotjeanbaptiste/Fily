"""Mise à jour automatique : versions, lecture de la release GitHub, empreinte, commande d'installation."""
import hashlib
import io
import json

import pytest

import mise_a_jour

RELEASE = {"tag_name": "v9.0.0", "html_url": "https://github.com/x/releases/v9.0.0", "assets": [
    {"name": "Fily-9.0.0.msi", "browser_download_url": "https://x/Fily-9.0.0.msi"},
    {"name": "Fily-9.0.0.msi.sha256", "browser_download_url": "https://x/Fily-9.0.0.msi.sha256"}]}


@pytest.fixture(autouse=True)
def _essai_a_part(monkeypatch, tmp_path_factory):
    """La note de la dernière mise à jour tentée n'est jamais écrite dans le vrai dossier de Fily."""
    monkeypatch.setattr(mise_a_jour, "ESSAI", tmp_path_factory.mktemp("fily") / "Fily" / "mise-a-jour.txt")


def _faux_github(monkeypatch, msi=b"MSI", empreinte=None):
    corps = {"api.github.com": json.dumps(RELEASE).encode(), ".sha256": f"{empreinte or hashlib.sha256(msi).hexdigest()}  Fily.msi".encode(),
             ".msi": msi}
    def urlopen(req, timeout=None):
        url = req.full_url
        return io.BytesIO(next(v for k, v in corps.items() if k in url and (k != ".msi" or url.endswith(".msi"))))
    monkeypatch.setattr(mise_a_jour.urllib.request, "urlopen", urlopen)


def test_versions():
    assert mise_a_jour.plus_recente("v0.10.0", "0.9.3") and not mise_a_jour.plus_recente("v0.2.0", "0.2.0")


def test_preparer_verifie_l_empreinte(monkeypatch, tmp_path):
    _faux_github(monkeypatch)
    info = mise_a_jour.derniere_version(mise_a_jour.DEPOT)
    assert info["version"] == "v9.0.0" and info["nom"] == "Fily-9.0.0.msi"
    assert mise_a_jour.preparer(info, tmp_path).read_bytes() == b"MSI"
    _faux_github(monkeypatch, empreinte="0" * 64)
    with pytest.raises(ValueError):
        mise_a_jour.preparer(info, tmp_path)
    assert not (tmp_path / "Fily-9.0.0.msi").exists()


def test_au_demarrage(monkeypatch, tmp_path):
    lance = []
    monkeypatch.setattr(mise_a_jour, "lancer_detache", lance.append)
    monkeypatch.setattr(mise_a_jour, "dossier_telechargement", lambda: tmp_path)
    _faux_github(monkeypatch)
    assert mise_a_jour.au_demarrage() is False          # depuis le code : jamais de mise à jour
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", True)
    assert mise_a_jour.au_demarrage() is True and "/passive" in lance[0][-1]
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: (_ for _ in ()).throw(OSError("hors ligne")))
    assert mise_a_jour.au_demarrage() is False          # sans connexion : Fily démarre normalement


def test_installation_ratee_ne_recommence_pas(monkeypatch, tmp_path):
    """Fily relancé après une installation ratée : la même version n'est plus tentée du jour, Fily s'ouvre."""
    lance = []
    monkeypatch.setattr(mise_a_jour, "lancer_detache", lance.append)
    monkeypatch.setattr(mise_a_jour, "dossier_telechargement", lambda: tmp_path)
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", True)
    _faux_github(monkeypatch)
    assert [mise_a_jour.au_demarrage() for _ in range(3)] == [True, False, False] and len(lance) == 1
    mise_a_jour.ESSAI.write_text("v9.0.0 2026-01-01", encoding="utf-8")   # un autre jour : nouvel essai
    assert mise_a_jour.au_demarrage() is True
    jour = mise_a_jour.ESSAI.read_text(encoding="utf-8").split()[1]
    mise_a_jour.ESSAI.write_text(f"v8.9.9 {jour}", encoding="utf-8")   # une version plus récente que la ratée : essayée tout de suite
    assert mise_a_jour.au_demarrage() is True and len(lance) == 3


def test_a_jour_efface_l_ancien_msi(monkeypatch, tmp_path):
    """Fily à jour : le .msi téléchargé pour la mise à jour déjà installée est effacé ; hors ligne, rien n'est touché."""
    (tmp_path / "Fily-0.1.0.msi").write_bytes(b"msi")
    monkeypatch.setattr(mise_a_jour, "dossier_telechargement", lambda: tmp_path)
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", True)
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: None)
    assert mise_a_jour.au_demarrage() is False and tmp_path.exists()
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: {"version": "0.0.1"})
    monkeypatch.setattr(mise_a_jour, "plus_recente", lambda version: False)
    assert mise_a_jour.au_demarrage() is False and not tmp_path.exists()
