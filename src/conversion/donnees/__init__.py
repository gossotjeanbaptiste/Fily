"""Conversions de tableaux : CSV, JSON (liste d'objets) et XLSX (première feuille)."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par donnees.nom
from ._colonnes import _colonnes  # noqa: E402,F401
from ._noms_uniques import _noms_uniques  # noqa: E402,F401
from ._cellule import _cellule  # noqa: E402,F401
from .lire_csv import lire_csv  # noqa: E402,F401
from .lire_json import lire_json  # noqa: E402,F401
from .lire_xlsx import lire_xlsx  # noqa: E402,F401
from .ecrire_csv import ecrire_csv  # noqa: E402,F401
from .ecrire_json import ecrire_json  # noqa: E402,F401
from .ecrire_xlsx import ecrire_xlsx  # noqa: E402,F401
from .convertir_donnees import convertir_donnees  # noqa: E402,F401
