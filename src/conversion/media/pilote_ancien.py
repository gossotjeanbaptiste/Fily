import subprocess

from conversion import media


def pilote_ancien():
    """Vrai si une carte NVIDIA est là mais que son pilote est trop ancien pour notre ffmpeg (il le dit dans ses erreurs)."""
    exe = media.ffmpeg_exe()
    if not exe:
        return False
    try:
        r = subprocess.run([exe, "-loglevel", "error", "-f", "lavfi", "-i", "color=size=256x256:duration=0.2",
                            "-c:v", "h264_nvenc", "-f", "null", "-"],
                           capture_output=True, timeout=20, creationflags=media.SANS_FENETRE)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return b"Driver does not support the required nvenc API version" in r.stderr
