"""Retouche d'une image (page Retoucher) : tourner, retourner en miroir, cacher des zones, recadrer, redimensionner."""

SORTIES = {"jpg": 92, "png": None, "webp": 90}   # formats proposés, avec leur qualité
PIXELS_MAX = 300_000_000   # comme à l'ouverture d'une image (images.Image.MAX_IMAGE_PIXELS)

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par retouche.nom
from ._cacher import _cacher  # noqa: E402,F401
from ._appliquer import _appliquer  # noqa: E402,F401
from .retoucher import retoucher  # noqa: E402,F401
