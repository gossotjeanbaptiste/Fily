"""Paramètres de Fily, gardés sur ce PC dans %LOCALAPPDATA%\\Fily\\parametres.json (hors du dossier d'installation :
ils survivent aux mises à jour)."""
import os
from pathlib import Path

FICHIER = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Fily" / "parametres.json"
DEFAUT = {"sans_limite": False,   # pas de limite de taille par fichier envoyé
          "coeurs": 0}            # jauge Ménager le PC : cœurs permis aux conversions (0 : la moitié)
LIMITE = 8 * 1024 ** 3            # 8 Go par fichier, tant que sans_limite est faux

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par parametres.nom
from .lire_parametres import lire_parametres  # noqa: E402,F401
from .ecrire_parametres import ecrire_parametres  # noqa: E402,F401
from .limite import limite  # noqa: E402,F401
from .priorite import priorite  # noqa: E402,F401
from .coeurs import coeurs  # noqa: E402,F401
from .brider import brider  # noqa: E402,F401
