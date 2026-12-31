"""Mise à jour automatique : versions, lecture de la release GitHub, empreinte, commande d'installation."""
import hashlib
import io
import json

import pytest

import mise_a_jour
import web
from web import routes

RELEASE = {"tag_name": "v9.0.0", "html_url": "https://github.com/x/releases/v9.0.0", "assets": [
    {"name": "Fily-9.0.0.msi", "browser_download_url": "https://x/Fily-9.0.0.msi"},
    {"name": "Fily-9.0.0.msi.sha256", "browser_download_url": "https://x/Fily-9.0.0.msi.sha256"}]}


@pytest.fixture(autouse=True)
def dossier(monkeypatch, tmp_path):
    """Rien n'est lu ni écrit dans les vrais dossiers de Fily ; la recherche en arrière-plan se fait sur place."""
    monkeypatch.setattr(mise_a_jour, "ESSAI", tmp_path / "Fily" / "mise-a-jour.txt")
    monkeypatch.setattr(mise_a_jour, "NOTE", tmp_path / "maj" / "pret.json")
    monkeypatch.setitem(mise_a_jour.PRETE, "version", None)
    return tmp_path / "maj"


@pytest.fixture
def lance(monkeypatch):
    """Fily installé ; renvoie les installations lancées (aucune pour de vrai)."""
    lance = []
    monkeypatch.setattr(mise_a_jour, "lancer_detache", lance.append)
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", True)
    monkeypatch.setattr(mise_a_jour, "surveiller", lambda: mise_a_jour.chercher())   # une seule recherche, pas toutes les 6 heures
    monkeypatch.setattr("threading.Thread", lambda target, daemon: type("Fil", (), {"start": staticmethod(target)}))
    return lance


def _faux_github(monkeypatch, msi=b"MSI", empreinte=None):
    corps = {"api.github.com": json.dumps(RELEASE).encode(), ".sha256": f"{empreinte or hashlib.sha256(msi).hexdigest()}  Fily.msi".encode(),
             ".msi": msi}
    def urlopen(req, timeout=None):
        url = req.full_url
        return io.BytesIO(next(v for k, v in corps.items() if k in url and (k != ".msi" or url.endswith(".msi"))))
    monkeypatch.setattr(mise_a_jour.urllib.request, "urlopen", urlopen)


def test_versions():
    assert mise_a_jour.plus_recente("v0.10.0", "0.9.3") and not mise_a_jour.plus_recente("v0.2.0", "0.2.0")


def test_preparer_verifie_l_empreinte(monkeypatch, dossier):
    _faux_github(monkeypatch)
    info = mise_a_jour.derniere_version(mise_a_jour.DEPOT)
    assert info["version"] == "v9.0.0" and info["nom"] == "Fily-9.0.0.msi"
    mise_a_jour.preparer(info)
    assert mise_a_jour.pret() == ("v9.0.0", dossier / "Fily-9.0.0.msi")
    (dossier / "Fily-9.0.0.msi").write_bytes(b"autre")   # modifié depuis le téléchargement : jamais installé
    assert mise_a_jour.pret() is None
    _faux_github(monkeypatch, empreinte="0" * 64)
    with pytest.raises(ValueError):
        mise_a_jour.preparer(info)
    assert not (dossier / "Fily-9.0.0.msi").exists() and mise_a_jour.pret() is None


def test_telechargee_puis_installee_au_lancement_suivant(monkeypatch, lance):
    _faux_github(monkeypatch)
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", False)
    assert mise_a_jour.au_demarrage() is False and mise_a_jour.pret() is None   # depuis le code : jamais de mise à jour
    monkeypatch.setattr(mise_a_jour, "INSTALLEE", True)
    assert mise_a_jour.au_demarrage() is False and not lance   # Fily s'ouvre, la nouvelle version arrive derrière
    assert mise_a_jour.PRETE["version"] == "v9.0.0"   # la page propose de redémarrer
    assert mise_a_jour.au_demarrage() is True and "/passive" in lance[0][-1] and "Fily-9.0.0.msi" in lance[0][-1]


def test_hors_ligne_fily_s_ouvre(monkeypatch, lance):
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: (_ for _ in ()).throw(OSError("hors ligne")))
    assert mise_a_jour.au_demarrage() is False and not lance


def test_installation_ratee_ne_recommence_pas(monkeypatch, lance):
    """Fily relancé après une installation ratée : la même version n'est plus tentée du jour, ni téléchargée à nouveau."""
    _faux_github(monkeypatch)
    recues = []
    vrai = mise_a_jour.preparer
    monkeypatch.setattr(mise_a_jour, "preparer", lambda info: (recues.append(info["version"]), vrai(info)))
    assert [mise_a_jour.au_demarrage() for _ in range(4)] == [False, True, False, False]
    assert len(lance) == 1 and recues == ["v9.0.0"]
    assert mise_a_jour.PRETE["version"] is None and mise_a_jour.installer() is False   # la page ne la propose plus non plus
    mise_a_jour.ESSAI.write_text("v9.0.0 2026-01-01", encoding="utf-8")   # un autre jour : nouvel essai
    assert mise_a_jour.au_demarrage() is True
    jour = mise_a_jour.ESSAI.read_text(encoding="utf-8").split()[1]
    mise_a_jour.ESSAI.write_text(f"v8.9.9 {jour}", encoding="utf-8")   # plus récente que la ratée : essayée tout de suite
    assert mise_a_jour.au_demarrage() is True and len(lance) == 3


def test_a_jour_efface_l_ancien_msi(monkeypatch, lance, dossier):
    """Fily à jour : le .msi déjà installé est effacé ; sans réponse de GitHub, rien n'est touché."""
    dossier.mkdir()
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: None)
    assert mise_a_jour.au_demarrage() is False and dossier.exists()
    monkeypatch.setattr(mise_a_jour, "derniere_version", lambda depot: {"version": "0.0.1"})
    monkeypatch.setattr(mise_a_jour, "plus_recente", lambda version: False)
    assert mise_a_jour.au_demarrage() is False and not dossier.exists()


def test_recherche_repetee(monkeypatch):
    """Fily peut tourner des jours près de l'horloge : une nouvelle recherche toutes les 6 heures."""
    recherches, attentes = [], []
    monkeypatch.setattr(mise_a_jour, "chercher", lambda: recherches.append(1))

    def attendre(secondes):
        attentes.append(secondes)
        if len(attentes) == 3:
            raise InterruptedError
    monkeypatch.setattr("time.sleep", attendre)
    with pytest.raises(InterruptedError):
        mise_a_jour.surveiller()
    assert len(recherches) == 3 and attentes == [6 * 3600] * 3


def test_route_attend_les_travaux_et_les_fichiers_enregistres(monkeypatch, tmp_path):
    """La page sait ce qu'un redémarrage couperait ou effacerait ; un travail en cours l'empêche."""
    client = web.creer_app().test_client()
    installations, arrets = [], []
    monkeypatch.setattr(mise_a_jour, "installer", lambda: installations.append(1) or len(installations) > 1)
    monkeypatch.setattr(routes, "quitter", lambda: arrets.append(1) or {"ok": True})
    monkeypatch.setitem(mise_a_jour.PRETE, "version", "v9.0.0")
    (tmp_path / "a.txt").write_bytes(b"abc" * 100_000)
    tache = {"status": "working", "name": "a.txt", "out": tmp_path / "a.txt", "page": "convertir"}
    monkeypatch.setattr(web, "TACHES", {"a": tache})
    assert client.get("/api/mise-a-jour").json == {"version": "v9.0.0", "travaux": True, "a_enregistrer": False}
    assert client.post("/api/mise-a-jour").status_code == 409 and not installations
    tache["status"] = "done"
    assert client.get("/api/mise-a-jour").json["a_enregistrer"] is True
    client.get("/api/download/a", headers={"Sec-Fetch-Dest": "audio"}).get_data()   # écouté dans la page
    client.get("/api/download/a", buffered=False).close()   # enregistrement annulé
    assert client.get("/api/mise-a-jour").json["a_enregistrer"] is True
    assert len(client.get("/api/download/a").get_data()) == 300_000
    assert client.get("/api/mise-a-jour").json["a_enregistrer"] is False
    tache.pop("enregistre")
    client.post("/api/zip", json={"ids": ["a"]}).get_data()
    assert client.get("/api/mise-a-jour").json["a_enregistrer"] is False
    tache.update(page="lecture", enregistre=False)   # texte lu : aucun fichier créé
    assert client.get("/api/mise-a-jour").json["a_enregistrer"] is False
    assert client.post("/api/mise-a-jour").status_code == 409 and not arrets   # installation impossible : Fily reste ouvert
    assert client.post("/api/mise-a-jour").status_code == 200 and arrets
