"""Conversions d'images (Pillow ; pillow-heif pour les photos HEIC, resvg pour les SVG, imagecodecs pour les JPEG XL,
rawpy pour les photos RAW ; OpenCV et le modèle IS-Net pour enlever le fond)."""
import os
from pathlib import Path

from PIL import Image

import formats  # noqa: F401  (active la lecture des HEIC)

# Pillow refuse au double de cette valeur, contre les fichiers piégés : 300 mégapixels (les téléphones montent à 200)
Image.MAX_IMAGE_PIXELS = 150_000_000
DETAILS = 0x8769   # sous-ensemble Exif d'une photo (dates, réglages)
COTE_MAX = {"webp": 16383, "jpg": 65500, "pdf": 65500, "gif": 65535, "avif": 65536}   # pixels, limites de ces formats
FORMATS_PIL = {"jpg": "JPEG", "tiff": "TIFF", "ico": "ICO", "avif": "AVIF"}
# page Alléger : qualité la plus basse encore correcte, moyenne, et la meilleure ; du format le plus efficace au moins efficace
QUALITES = {"avif": (45, 63, 80), "webp": (55, 75, 90), "jpg": (60, 78, 92), "pdf": (60, 78, 92)}
# modèle qui enlève le fond, récupéré à la première image (_modele_fond.py)
MODELE_FOND = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Fily" / "isnet-general-use.onnx"
MODELE_FOND_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"
MODELE_FOND_SHA256 = "60920e99c45464f2ba57bee2ad08c919a52bbf852739e96947fbb4358c0d964a"

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par images.nom
from ._adapter import _adapter  # noqa: E402,F401
from ._aplatir import _aplatir  # noqa: E402,F401
from ._charger import _charger  # noqa: E402,F401
from ._couleurs_et_date import _couleurs_et_date  # noqa: E402,F401
from ._depuis_tableau import _depuis_tableau  # noqa: E402,F401
from ._enlever_fond import _enlever_fond  # noqa: E402,F401
from ._modele_fond import _modele_fond  # noqa: E402,F401
from ._echantillon import _echantillon  # noqa: E402,F401
from ._encoder import _encoder  # noqa: E402,F401
from ._ouvrir import _ouvrir  # noqa: E402,F401
from ._plus_petite import _plus_petite  # noqa: E402,F401
from ._poser_apercus import _poser_apercus  # noqa: E402,F401
from ._profil_et_date import _profil_et_date  # noqa: E402,F401
from ._meilleure_qualite import _meilleure_qualite  # noqa: E402,F401
from .alleger_image import alleger_image  # noqa: E402,F401
from .convertir_image import convertir_image  # noqa: E402,F401
