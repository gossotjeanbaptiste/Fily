"""Conversions audio et vidéo avec ffmpeg (embarqué par imageio-ffmpeg), avec suivi de l'avancement."""
import subprocess
import sys

SANS_FENETRE = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # pas de console qui clignote

# options ffmpeg par format de sortie
ARGUMENTS = {
    "gif": ["-vf", "fps=12,scale='min(640,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", "-an"],
    "webm": ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "0", "-crf", "32", "-c:a", "libopus"],
    "mp4": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart"],
    "mov": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac"],
    "mkv": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-c:a", "aac"],
    "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame"],
    "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    "wav": ["-vn", "-c:a", "pcm_s16le"],
    "flac": ["-vn", "-c:a", "flac"],
    "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "5"],
    "m4a": ["-vn", "-c:a", "aac", "-b:a", "192k"],
}

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par media.nom
from .ffmpeg_exe import ffmpeg_exe  # noqa: E402,F401
from ._entete import _entete  # noqa: E402,F401
from .duree import duree  # noqa: E402,F401
from .pistes import pistes  # noqa: E402,F401
from ._meilleure import _meilleure  # noqa: E402,F401
from ._possible import _possible  # noqa: E402,F401
from ._defaut import _defaut  # noqa: E402,F401
from ._carte import _carte  # noqa: E402,F401
from .convertir_media import convertir_media  # noqa: E402,F401
