"""Photos et scans : orientation, gris 16 bits, plusieurs pages."""
import numpy
import pypdfium2
import pytest
from PIL import Image

from conversion import convertir


def _photo_couchee():
    """Photo de téléphone tenue droite : pixels couchés (60 x 40), haut de la scène à gauche, et la note « à tourner »."""
    im = Image.new("RGB", (60, 40), "blue")
    im.paste("red", (0, 0, 20, 40))
    exif = Image.Exif()
    exif[0x0112] = 6
    return im, exif


def _redressee(chemin):
    with Image.open(chemin) as im:
        haut, bas = im.convert("RGB").getpixel((20, 5)), im.convert("RGB").getpixel((20, 50))
        return im.size == (40, 60) and im.getexif().get(0x0112, 1) == 1 and haut[0] > 150 > haut[2] and bas[2] > 150 > bas[0]


@pytest.mark.parametrize("cible", ["png", "webp", "avif", "gif", "bmp", "tiff"])
def test_photo_de_telephone_redressee(tmp_path, cible):
    im, exif = _photo_couchee()
    im.save(tmp_path / "photo.jpg", exif=exif, quality=95)
    assert _redressee(convertir(tmp_path / "photo.jpg", cible, tmp_path))


def test_photo_mpo_redressee_et_pas_animee(tmp_path):
    """JPG d'iPhone avec une image de service à la suite (MPO) : une photo, pas une animation de deux images."""
    im, exif = _photo_couchee()
    im.save(tmp_path / "photo.jpg", "MPO", save_all=True, append_images=[Image.new("RGB", (30, 20), "white")], exif=exif)
    sortie = convertir(tmp_path / "photo.jpg", "webp", tmp_path)
    assert _redressee(sortie)
    with Image.open(sortie) as webp:
        assert getattr(webp, "n_frames", 1) == 1


@pytest.mark.parametrize("cible", ["jpg", "webp", "png", "pdf"])
def test_gris_16_bits_garde_ses_niveaux(tmp_path, cible):
    degrade = numpy.tile(numpy.linspace(0, 65535, 256).astype("uint16"), (32, 1))
    Image.fromarray(degrade).save(tmp_path / "radio.png" if cible != "png" else tmp_path / "radio.tiff")
    source = next(tmp_path.glob("radio.*"))
    sortie = convertir(source, cible, tmp_path)
    if cible == "pdf":
        with pypdfium2.PdfDocument(str(sortie)) as pdf:
            image = pdf[0].render(scale=1).to_pil().convert("L")
    else:
        with Image.open(sortie) as im:
            image = im.convert("L")
    for x in (32, 128, 224):
        assert abs(image.getpixel((x, 16)) - x) <= 6


def test_tiff_de_plusieurs_pages_en_pdf(tmp_path):
    pages = [Image.new("RGB", (50, 70), "red"), Image.new("1", (50, 70), 1), Image.new("RGBA", (70, 50), "blue")]
    pages[0].save(tmp_path / "scan.tiff", save_all=True, append_images=pages[1:])
    with pypdfium2.PdfDocument(str(convertir(tmp_path / "scan.tiff", "pdf", tmp_path))) as pdf:
        assert [p.get_size() for p in pdf] == [(50, 70), (50, 70), (70, 50)]
        couleurs = [p.render().to_pil().convert("RGB").getpixel((25, 25)) for p in pdf]
    assert couleurs[0][0] > 200 > couleurs[0][2] and min(couleurs[1]) > 240 and couleurs[2][2] > 200 > couleurs[2][0]
