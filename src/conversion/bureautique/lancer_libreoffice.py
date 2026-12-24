import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import conversion
from conversion import bureautique


def lancer_libreoffice(source, dossier, progression, vers="pdf"):
    """Convertit source en PDF (ou en DOCX) avec LibreOffice, sans fenêtre ; renvoie le fichier, rangé dans dossier.
    progression est appelée pendant l'attente : si elle lève une erreur (fichier retiré), LibreOffice est arrêté."""
    exe = bureautique.soffice_exe()
    if not exe:
        raise conversion.ErreurConversion(bureautique.ABSENT)
    with tempfile.TemporaryDirectory(dir=dossier, ignore_cleanup_errors=True) as tmp:
        profil = Path(tmp) / "profil"
        (profil / "user").mkdir(parents=True)
        (profil / "user" / "registrymodifications.xcu").write_text(bureautique.REGLAGES, encoding="utf-8")
        # profil à part : n'interfère pas avec un LibreOffice ouvert par l'utilisateur, ni avec une autre conversion
        commande = [exe, f"-env:UserInstallation={profil.as_uri()}", "--headless", "--norestore", "--nologo",
                    "--nolockcheck", "--convert-to", vers, "--outdir", str(Path(tmp) / "sortie"), str(source)]
        proc = subprocess.Popen(commande, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=bureautique.SANS_FENETRE)
        debut = time.monotonic()
        try:
            while proc.poll() is None:
                progression(None)
                if time.monotonic() - debut > bureautique.LIMITE:
                    raise conversion.ErreurConversion("LibreOffice ne répond plus.")
                time.sleep(0.3)
        except BaseException:
            # soffice.exe lance soffice.bin : on arrête les deux
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True,
                           creationflags=bureautique.SANS_FENETRE)
            proc.kill()
            raise
        produit = Path(tmp) / "sortie" / f"{source.stem}.{vers}"
        if not produit.is_file() or produit.stat().st_size == 0:
            raise conversion.ErreurConversion("LibreOffice n'a pas pu convertir ce document.")
        return Path(shutil.move(produit, Path(dossier) / f"{source.stem}.libreoffice.{vers}"))
