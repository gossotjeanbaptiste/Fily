import io
import subprocess

from PIL import Image

import conversion
from conversion import media


def _vue_video(exe, fichier, instant):
    """L'image de la vidéo à cet instant (secondes), redressée comme à la lecture."""
    r = subprocess.run([exe, "-hide_banner", "-loglevel", "error", "-ss", f"{instant:.3f}", "-i", str(fichier), "-frames:v", "1",
                        "-c:v", "png", "-f", "image2pipe", "-"], capture_output=True, creationflags=media.SANS_FENETRE)
    if not r.stdout:
        raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")
