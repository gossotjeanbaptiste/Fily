"""Impression 3D : G-code binaire de Prusa (.bgcode) vers G-code texte, ou vers son image d'aperçu.

Écrit d'après la spécification publiée du format (github.com/prusa3d/libbgcode, doc/specifications.md), sans son code.
Le fichier est une suite de blocs : informations, aperçus, réglages du slicer, puis le G-code par morceaux de 64 Ko."""
import re

FICHIER, GCODE, SLICER, IMPRIMANTE, IMPRESSION, APERCU = range(6)   # types de blocs
BLOC_MAX = 64 << 20   # taille d'un bloc : au-delà, fichier piégé ou endommagé
ENDOMMAGE = "Fichier BGCODE illisible ou endommagé."
VIDES = re.compile(rb"^[ \t;]*\n", re.M)   # lignes sans contenu

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par impression.nom
from ._heatshrink import _heatshrink  # noqa: E402,F401
from ._meatpack import _meatpack  # noqa: E402,F401
from ._blocs import _blocs  # noqa: E402,F401
from .convertir_bgcode import convertir_bgcode  # noqa: E402,F401
