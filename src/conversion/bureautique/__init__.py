"""Documents bureautiques (Word, OpenDocument, RTF, PowerPoint) et classeurs en PDF, en images ou en Word récent, par un
LibreOffice déjà installé sur le PC : Fily ne le télécharge pas. Chaque conversion a son propre profil LibreOffice, macros coupées."""
import subprocess
import sys

LIMITE = 300   # secondes : au-delà, LibreOffice est considéré comme bloqué
SANS_FENETRE = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
ABSENT = "Il faut LibreOffice pour ce format : installez-le depuis libreoffice.org, puis réessayez."

# réglages du profil : macros jamais exécutées, aucun lien vers une ressource extérieure suivi
REGLAGES = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="BlockUntrustedRefererLinks" oor:op="fuse"><value>true</value></prop></item>
</oor:items>
"""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par bureautique.nom
from .soffice_exe import soffice_exe  # noqa: E402,F401
from .lancer_libreoffice import lancer_libreoffice  # noqa: E402,F401
from .convertir_bureautique import convertir_bureautique  # noqa: E402,F401
