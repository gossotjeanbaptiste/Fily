"""Paramètres de Fily, gardés sur ce PC dans %LOCALAPPDATA%\\Fily\\parametres.json (hors du dossier d'installation :
ils survivent aux mises à jour)."""
import os
import threading
from pathlib import Path

FICHIER = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Fily" / "parametres.json"
DEFAUT = {"sans_limite": False,   # pas de limite de taille par fichier envoyé
          "coeurs": 0,            # jauge Ménager le PC : cœurs permis aux conversions (0 : la moitié)
          "video_codec": "origine", "video_carte": False, "video_qualite": "equilibree"}   # encodage des vidéos (media._essais)
CHOIX = {"video_codec": ("origine", "h264", "h265", "av1"),   # valeurs permises ; les autres clés n'ont que leur type
         "video_qualite": ("legere", "equilibree", "haute", "maximale")}
VERROU = threading.RLock()       # une lecture ne voit jamais un fichier à moitié écrit, deux écritures ne se mélangent pas
LIMITE = 8 * 1024 ** 3            # 8 Go par fichier, tant que sans_limite est faux

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par parametres.nom
from ._valide import _valide  # noqa: E402,F401
from .lire_parametres import lire_parametres  # noqa: E402,F401
from .ecrire_parametres import ecrire_parametres  # noqa: E402,F401
from .limite import limite  # noqa: E402,F401
from .priorite import priorite  # noqa: E402,F401
from .coeurs import coeurs  # noqa: E402,F401
from .brider import brider  # noqa: E402,F401
