import re
import subprocess

from conversion import media


def duree(exe, source):
    """Durée en secondes lue dans l'en-tête affiché par « ffmpeg -i » (None si inconnue)."""
    r = subprocess.run([exe, "-hide_banner", "-i", str(source)], capture_output=True, text=True, errors="replace",
                       creationflags=media.SANS_FENETRE)
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else None
