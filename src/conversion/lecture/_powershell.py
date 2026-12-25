import logging
import os
import subprocess
import tempfile
from pathlib import Path

import conversion
import parametres
from conversion import lecture, media


def _powershell(*arguments, page_lue=lambda: None):
    """Lance lire.ps1. page_lue est appelé après chaque page ; une exception l'arrête (fichier retiré de la liste)."""
    exe = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    with tempfile.TemporaryFile() as erreurs:
        try:
            proc = subprocess.Popen([str(exe), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(lecture.SCRIPT), *arguments],
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=erreurs, text=True, errors="replace",
                                    creationflags=media.SANS_FENETRE | parametres.priorite())
        except OSError as e:
            raise conversion.ErreurConversion("Le moteur de lecture de Windows est introuvable sur ce PC.") from e
        with proc:
            parametres.brider(proc)
            try:
                for ligne in proc.stdout:
                    if ligne.strip() == "page":
                        page_lue()
            except BaseException:
                proc.kill()
                raise
        if proc.returncode:
            erreurs.seek(0)
            logging.getLogger("fily").warning("Lecture de Windows : %s", erreurs.read(4000).decode("utf-8", errors="replace"))
            raise conversion.ErreurConversion("Cette langue de lecture n'est plus installée dans Windows." if proc.returncode == 3
                                              else "Le moteur de lecture de Windows n'a pas répondu.")
