"""Routes du serveur web : une par fichier."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par routes.nom
from .accueil import accueil  # noqa: E402,F401
from .fichier_statique import fichier_statique  # noqa: E402,F401
from .info import info  # noqa: E402,F401
from .cibles_possibles import cibles_possibles  # noqa: E402,F401
from ._executer import _executer  # noqa: E402,F401
from .convertir import convertir  # noqa: E402,F401
from .tache import tache  # noqa: E402,F401
from .telecharger import telecharger  # noqa: E402,F401
from .archive import archive  # noqa: E402,F401
from .quitter import quitter  # noqa: E402,F401
