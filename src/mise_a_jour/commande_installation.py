import os
import sys
from pathlib import Path

import mise_a_jour


def commande_installation(msi, pid=None, exe=None):
    """Commande PowerShell : attend la fermeture de Fily, installe (barre de progression, aucune question ; journal
    à côté du .msi), relance Fily."""
    journal = Path(msi).with_suffix(".txt")
    script = (f"Wait-Process -Id {pid or os.getpid()} -ErrorAction SilentlyContinue; "
              f"Start-Process msiexec.exe -Wait -ArgumentList "
              f"'/i',{mise_a_jour._ps(chr(34) + str(msi) + chr(34))},'/passive','/norestart','/l*v',{mise_a_jour._ps(chr(34) + str(journal) + chr(34))}; "
              f"Start-Process {mise_a_jour._ps(exe or sys.executable)}")
    return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script]
