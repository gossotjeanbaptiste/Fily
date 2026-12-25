"""Enlever le fond d'une image, sans télécharger le modèle : un faux réseau garde la moitié gauche."""
import hashlib
import io
import time

import cv2
import numpy
import pytest
from PIL import Image

import conversion
import mise_a_jour
import web
from conversion import convertir, images


class _FauxReseau:
    masque = numpy.zeros((1, 1, 1024, 1024), numpy.float32)
    masque[..., :512] = 1

    def setInput(self, vue):
        assert vue.shape == (1, 3, 1024, 1024) and vue.dtype == numpy.float32 and -0.5 <= vue.min() <= vue.max() <= 0.5

    def forward(self):
        return self.masque


@pytest.fixture
def modele(monkeypatch, tmp_path):
    fichier = tmp_path / "modèle" / "isnet.onnx"
    fichier.parent.mkdir()
    fichier.write_bytes(b"modele")
    monkeypatch.setattr(images, "MODELE_FOND", fichier)
    monkeypatch.setattr(cv2.dnn, "readNetFromONNX", lambda tampon: _FauxReseau())


def _image(tmp_path, nom="photo.png", mode="RGB", couleur="red", **options):
    Image.new(mode, (80, 40), couleur).save(tmp_path / nom, **options)
    return tmp_path / nom


def _pixels(chemin):
    with Image.open(chemin) as im:
        im = im.convert("RGBA")
        return im.getpixel((10, 20)), im.getpixel((70, 20))


@pytest.mark.parametrize("cible", ["png", "webp", "tiff", "avif", "gif", "ico"])
def test_fond_transparent(modele, tmp_path, cible):
    """Même en gardant le format d'origine (PNG vers PNG), et sans toucher à la source."""
    source = _image(tmp_path)
    sortie = convertir(source, cible, tmp_path, fond=True)
    assert sortie != source and source.exists()
    sujet, fond = _pixels(sortie) if cible != "ico" else (None, None)
    if cible != "ico":   # icône : recentrée sur un carré, les positions changent
        assert sujet[3] == 255 and sujet[0] > 240 and fond[3] == 0


@pytest.mark.parametrize("cible", ["jpg", "bmp"])
def test_fond_blanc_sans_transparence(modele, tmp_path, cible):
    sujet, fond = _pixels(convertir(_image(tmp_path), cible, tmp_path, fond=True))
    assert sujet[0] > 240 > 20 > sujet[1] and min(fond) > 250


def test_ce_qui_etait_transparent_le_reste(modele, tmp_path):
    sujet, _ = _pixels(convertir(_image(tmp_path, mode="RGBA", couleur=(255, 0, 0, 0)), "png", tmp_path, fond=True))
    assert sujet[3] == 0


def test_photo_couchee_redressee_avant_le_detourage(modele, tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6
    with Image.open(convertir(_image(tmp_path, "photo.jpg", exif=exif), "png", tmp_path, fond=True)) as im:
        assert im.size == (40, 80) and im.getpixel((5, 70))[3] == 255 and im.getpixel((35, 10))[3] == 0


def test_animation_refusee_et_image_sans_sujet(modele, monkeypatch, tmp_path):
    gif = _image(tmp_path, "anime.gif", save_all=True, append_images=[Image.new("RGB", (80, 40), "blue")])
    with pytest.raises(conversion.ErreurConversion, match="image fixe"):
        convertir(gif, "webp", tmp_path, fond=True)
    monkeypatch.setattr(_FauxReseau, "masque", numpy.full((1, 1, 1024, 1024), 0.04, numpy.float32))
    with pytest.raises(conversion.ErreurConversion, match="Aucun sujet"):
        convertir(_image(tmp_path), "png", tmp_path, fond=True)


def test_modele_verifie_et_recupere_une_fois(monkeypatch, tmp_path):
    """Empreinte différente : rien ne reste, et Réessayer marche tout de suite. Retiré de la liste : arrêt net."""
    fichier, demandes, suivi = tmp_path / "Fily" / "isnet.onnx", [], []

    class Reponse(io.BytesIO):
        headers = {"Content-Length": "6"}

    def urlopen(req, timeout):
        demandes.append(req.full_url)
        return Reponse(b"modele")
    monkeypatch.setattr(mise_a_jour.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(images, "MODELE_FOND", fichier)
    with pytest.raises(conversion.ErreurConversion, match="connexion"):
        images._modele_fond(suivi.append)
    assert list(fichier.parent.iterdir()) == [] and suivi == [1.0]

    def abandon(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    monkeypatch.setattr(images, "MODELE_FOND_SHA256", hashlib.sha256(b"modele").hexdigest())
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        images._modele_fond(abandon)
    assert list(fichier.parent.iterdir()) == []
    assert images._modele_fond(suivi.append) == images._modele_fond(suivi.append) == fichier
    assert len(demandes) == 3 and list(fichier.parent.iterdir()) == [fichier]


def test_route_meme_format_seulement_sans_le_fond(modele, monkeypatch, tmp_path):
    monkeypatch.setattr(web, "TRAVAIL", tmp_path)
    client = web.creer_app().test_client()
    contenu = _image(tmp_path).read_bytes()

    def envoyer(cible, **champs):
        return client.post("/api/convert", data={"file": (io.BytesIO(contenu), "été.png"), "target": cible, **champs})
    assert envoyer("png").status_code == 422
    assert envoyer("mp3", fond="1").status_code == 422
    contenu, png = b"%PDF-1.4\n%%EOF", contenu
    assert "Seule une image" in envoyer("png", fond="1").get_json()["error"]   # un PDF se convertit en PNG, sans être détouré
    contenu = png
    jid = envoyer("png", fond="1").get_json()["id"]
    for _ in range(100):
        tache = client.get(f"/api/job/{jid}").get_json()
        if tache["status"] != "working":
            break
        time.sleep(0.05)
    assert tache["status"] == "done" and tache["name"] == "été-sans-fond.png" and tache["page"] == "detourer"
    assert _pixels(io.BytesIO(client.get(f"/api/download/{jid}").data))[1][3] == 0
    avant, apres = (_pixels(io.BytesIO(client.get(f"/api/apercu/{jid}/{vue}").data)) for vue in ("avant", "apres"))
    assert avant[1][3] == 255 and apres[0][3] == 255 and apres[1][3] == 0
    assert client.get(f"/api/apercu/{jid}/entree").status_code == client.get("/api/apercu/x/avant").status_code == 404
