import os
import shutil
from pathlib import Path


def soffice_exe():
    """soffice.exe d'un LibreOffice installé (registre, Program Files, PATH), ou None."""
    candidats = []
    try:
        import winreg
        for racine in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for cle in (r"SOFTWARE\LibreOffice\UNO\InstallPath", r"SOFTWARE\WOW6432Node\LibreOffice\UNO\InstallPath"):
                try:
                    candidats.append(Path(winreg.QueryValue(racine, cle)) / "soffice.exe")
                except OSError:
                    pass
    except ImportError:   # hors de Windows
        pass
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432"):
        if os.environ.get(variable):
            candidats.append(Path(os.environ[variable]) / "LibreOffice" / "program" / "soffice.exe")
    trouve = next((c for c in candidats if c.is_file()), None)
    return str(trouve) if trouve else shutil.which("soffice")
