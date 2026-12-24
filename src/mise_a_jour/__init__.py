"""Mises à jour automatiques de la version installée, depuis les versions publiées sur GitHub (comme LMAgent et
MyCMS).

Fily installé seulement (pas depuis le code) :
1. une fois ouvert, demande en arrière-plan à GitHub la dernière version publiée (tag vX.Y.Z) ;
2. si elle est plus récente, télécharge le .msi et son empreinte .sha256, et vérifie l'empreinte ;
3. au lancement suivant, lance l'installation sans questions, avec la fenêtre de progression de Windows (msiexec /passive ; installation
   par utilisateur : pas de demande d'autorisation), après la fermeture de Fily, puis relance Fily. Une même version
   n'est tentée qu'une fois par jour : si l'installation échoue, Fily s'ouvre quand même.
Aucun fichier converti n'est jamais envoyé. Sans connexion, Fily marche normalement.
"""
import subprocess  # noqa: F401  (lu par les fonctions du paquet)
import sys
import tempfile
import urllib.request  # noqa: F401  (lu par les fonctions du paquet)
from pathlib import Path

import parametres
from version import __version__

API = "https://api.github.com/repos/{depot}/releases/latest"
DEPOT = "gossotjeanbaptiste/Fily"
ESSAI = parametres.FICHIER.with_name("mise-a-jour.txt")   # dernière version tentée, et le jour
NOTE = Path(tempfile.gettempdir()) / "fily-mise-a-jour" / "pret.json"   # mise à jour prête, à côté de son .msi
INSTALLEE = bool(getattr(sys, "frozen", False))   # exe de PyInstaller (installé par le .msi)
ENTETES = {"User-Agent": f"Fily/{__version__}", "Accept": "application/vnd.github+json"}

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par mise_a_jour.nom
from .numero import numero  # noqa: E402,F401
from .plus_recente import plus_recente  # noqa: E402,F401
from .derniere_version import derniere_version  # noqa: E402,F401
from ._telecharger import _telecharger  # noqa: E402,F401
from .empreinte_attendue import empreinte_attendue  # noqa: E402,F401
from .empreinte import empreinte  # noqa: E402,F401
from .pret import pret  # noqa: E402,F401
from .preparer import preparer  # noqa: E402,F401
from ._ps import _ps  # noqa: E402,F401
from .commande_installation import commande_installation  # noqa: E402,F401
from .lancer_detache import lancer_detache  # noqa: E402,F401
from .chercher import chercher  # noqa: E402,F401
from .au_demarrage import au_demarrage  # noqa: E402,F401
