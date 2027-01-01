import functools
import subprocess

from conversion import media


@functools.lru_cache(maxsize=1)
def codecs_carte():
    """Codecs que la carte graphique de ce PC sait vraiment encoder : un essai de quelques images par codec, une fois
    par lancement (l'encodeur est toujours dans ffmpeg, mais la carte ou son pilote peut le refuser)."""
    exe = media.ffmpeg_exe()
    if not exe:
        return []

    def marche(options, niveaux):
        try:
            return subprocess.run([exe, "-loglevel", "error", "-f", "lavfi", "-i", "color=size=256x256:duration=0.2", "-pix_fmt", "yuv420p",
                                   *(o.format(niveaux["equilibree"]) for o in options), "-f", "null", "-"],
                                  capture_output=True, timeout=20, creationflags=media.SANS_FENETRE).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False
    return [codec for codec in ("h264", "h265", "av1") if any(marche(*carte[codec]) for carte in media.CARTES if codec in carte)]
