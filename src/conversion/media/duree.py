import re

from conversion import media


def duree(exe, source, entete=None):
    """Durée en secondes lue dans l'en-tête de « ffmpeg -i » (None si inconnue) ; entete : déjà lu (media._entete)."""
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", entete if entete is not None else media._entete(exe, source))
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else None
