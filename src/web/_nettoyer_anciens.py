import shutil
import sys
import time
from pathlib import Path


def _nettoyer_anciens(dossier_temp):
    """Efface les dossiers fily-* laissés par un Fily fermé brutalement (atexit n'a pas tourné).
    Un Fily ouvert garde son fichier .verrou ouvert : Windows refuse de l'effacer, et son dossier est laissé.
    Sans verrou (version d'avant), seul un dossier de plus de deux jours est effacé."""
    if sys.platform != "win32":   # ailleurs, un fichier ouvert s'efface : le verrou ne protégerait rien
        return
    for dossier in Path(dossier_temp).glob("fily-*"):
        verrou = dossier / ".verrou"
        try:
            if verrou.exists():
                verrou.unlink()   # échoue si un Fily ouvert le tient
            elif time.time() - dossier.stat().st_mtime < 2 * 86400:
                continue
        except OSError:
            continue
        shutil.rmtree(dossier, ignore_errors=True)
