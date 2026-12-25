import re
import subprocess

import conversion
from conversion import media


def _duree(exe, source, entete):
    """Durée en secondes : celle de l'en-tête, sinon (vidéo enregistrée par un navigateur) en parcourant le fichier."""
    total = media.duree(exe, source, entete)
    if not total:
        r = subprocess.run([exe, "-hide_banner", "-i", str(source), "-c", "copy", "-f", "null", "-"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", creationflags=media.SANS_FENETRE)
        temps = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
        total = int(temps[-1][0]) * 3600 + int(temps[-1][1]) * 60 + float(temps[-1][2]) if temps else 0
    if not total:
        raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
    return total
