"""Vraies photos RAW d'un appareil de chaque marque, vers chaque sortie. Trop lourdes pour le dépôt (20 Mo) : chacune est
téléchargée pour le test (raw.pixls.us, domaine public CC0), son empreinte vérifiée, puis effacée aussitôt.
À part de la suite, qui reste sans réseau : python -m pytest -m reseau"""
import hashlib
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

import formats
from conversion import convertir
from detection import detecter_fichier

PHOTOS = {   # extension : (fichier sur raw.pixls.us, SHA-256, taille développée, date de prise de vue)
    "cr2": ("2102/nice/Canon - EOS 40D - sRAW2 (sRAW) (3:2).CR2",
            "ba644e7dd2abe74eca260e67f0206ff113bf0f62e710f8130611e964d6be5bf1", (1944, 1296), "2017:12:18 20:05:21"),
    "cr3": ("4659/nice/Canon - EOS R6 - 3:2.CR3",
            "74abb0a113d075ad9887a058082f40dd2a938c4813a08474d82356f11a027778", (3407, 2271), "2021:05:12 12:21:21"),
    "nef": ("5227/nice/Nikon - D2H - 12bit 12bit compressed (Lossy (type 1)) (3:2).NEF",
            "155edb938f884ea7372ce98d4ff5f965c3e413b43b95bc9923da6e92082cf914", (2482, 1648), "2005:09:24 13:23:28"),
    "arw": ("1582/nice/Sony - ILCE-7S - 14bit 14bit compressed (3:2).ARW",
            "a35ebb2fbec929daa5beb20d1ce5c15a8aac7b1a7a231455387f3df8a7442e07", (2784, 1872), "2017:07:13 16:58:28"),
}


@pytest.fixture
def dossier():
    """Effacé dès la fin du test, même raté (tmp_path garderait les photos de trois lancements)."""
    with tempfile.TemporaryDirectory(prefix="fily-raw-") as d:
        yield Path(d)


@pytest.mark.reseau
@pytest.mark.parametrize("ext", PHOTOS)
def test_vraie_photo_raw(ext, dossier):
    fichier, empreinte, taille, date = PHOTOS[ext]
    try:
        with urllib.request.urlopen("https://raw.pixls.us/getfile.php/" + urllib.parse.quote(fichier), timeout=60) as r:
            contenu = r.read()
    except OSError as e:   # site en panne : rien à reprocher à Fily
        pytest.skip(f"photo non téléchargée : {e}")
    assert hashlib.sha256(contenu).hexdigest() == empreinte
    photo = dossier / f"photo.{ext}"
    photo.write_bytes(contenu)
    assert detecter_fichier(photo, "sans_extension") == ext
    for cible in formats.cibles(ext):
        sortie = convertir(photo, cible, dossier)
        assert detecter_fichier(sortie, "sans_extension") == cible
        if cible == "pdf":
            continue
        with Image.open(sortie) as im:
            assert im.size == (taille if cible != "ico" else (256, 256)), cible
            bas, haut = im.convert("L").getextrema()
            assert haut - bas > 150, cible   # ni noire, ni blanche, ni unie
            if cible in ("jpg", "png", "webp", "tiff", "avif"):
                assert im.getexif().get(0x0132) == date, cible
