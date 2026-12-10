"""Conversions d'images (Pillow, et pillow-heif pour les photos HEIC)."""
import formats  # noqa: F401  (active la lecture des HEIC)

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par images.nom
from ._aplatir import _aplatir  # noqa: E402,F401
from .convertir_image import convertir_image  # noqa: E402,F401
