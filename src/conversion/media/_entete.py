import subprocess

from conversion import media


def _entete(exe, source):
    """En-tête affiché par « ffmpeg -i » (durée, pistes), lu une fois par conversion."""
    return subprocess.run([exe, "-hide_banner", "-i", str(source)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=media.SANS_FENETRE).stderr
