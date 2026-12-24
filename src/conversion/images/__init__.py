"""Conversions d'images (Pillow ; pillow-heif pour les photos HEIC, resvg pour les SVG, imagecodecs pour les JPEG XL,
rawpy pour les photos RAW)."""
import formats  # noqa: F401  (active la lecture des HEIC)

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par images.nom
from ._adapter import _adapter  # noqa: E402,F401
from ._aplatir import _aplatir  # noqa: E402,F401
from ._depuis_tableau import _depuis_tableau  # noqa: E402,F401
from ._ouvrir import _ouvrir  # noqa: E402,F401
from .convertir_image import convertir_image  # noqa: E402,F401
