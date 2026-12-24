"""Conversions d'images (Pillow ; pillow-heif pour les photos HEIC, resvg pour les SVG, imagecodecs pour les JPEG XL,
rawpy pour les photos RAW)."""
from PIL import Image

import formats  # noqa: F401  (active la lecture des HEIC)

# Pillow refuse au double de cette valeur, contre les fichiers piégés : 300 mégapixels (les téléphones montent à 200)
Image.MAX_IMAGE_PIXELS = 150_000_000
DETAILS = 0x8769   # sous-ensemble Exif d'une photo (dates, réglages)
COTE_MAX = {"webp": 16383, "jpg": 65500, "pdf": 65500, "gif": 65535, "avif": 65536}   # pixels, limites de ces formats

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par images.nom
from ._adapter import _adapter  # noqa: E402,F401
from ._aplatir import _aplatir  # noqa: E402,F401
from ._depuis_tableau import _depuis_tableau  # noqa: E402,F401
from ._ouvrir import _ouvrir  # noqa: E402,F401
from ._profil_et_date import _profil_et_date  # noqa: E402,F401
from .convertir_image import convertir_image  # noqa: E402,F401
