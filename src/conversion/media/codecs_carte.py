import functools
import subprocess

from conversion import media


@functools.lru_cache(maxsize=1)
def codecs_carte():
    """Codecs que la carte graphique de ce PC (NVIDIA, Intel ou AMD) sait vraiment encoder : un essai de quelques images
    par encodeur, une fois par lancement (l'encodeur est toujours dans ffmpeg, mais la carte ou son pilote peut le refuser)."""
    exe = media.ffmpeg_exe()
    if not exe:
        return []

    def marche(encodeur):
        try:
            return subprocess.run([exe, "-loglevel", "error", "-f", "lavfi", "-i", "color=size=256x256:duration=0.2",
                                   *media._options(encodeur, "equilibree"), "-pix_fmt", "nv12", "-f", "null", "-"],
                                  capture_output=True, timeout=20, creationflags=media.SANS_FENETRE).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False
    return [codec for codec in ("h264", "h265", "av1") if any(marche(carte[codec]) for carte in media.CARTES)]
