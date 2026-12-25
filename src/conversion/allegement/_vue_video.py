import io
import subprocess

from PIL import Image

import conversion
from conversion import media


def _vue_video(exe, fichier, instant):
    """L'image de la vidéo à cet instant (secondes), redressée comme à la lecture ; la première si l'image s'arrête avant le son."""
    for debut in (instant, 0):
        r = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-ss", f"{debut:.3f}", "-i", str(fichier), "-frames:v", "1",
                            "-c:v", "png", "-f", "image2pipe", "-"], capture_output=True, creationflags=media.SANS_FENETRE)
        if r.stdout:
            return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
