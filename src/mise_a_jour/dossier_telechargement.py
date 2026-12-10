import shutil
import tempfile
from pathlib import Path


def dossier_telechargement():
    """Dossier temporaire fily-mise-a-jour/, vidé à chaque téléchargement : rien ne s'accumule."""
    d = Path(tempfile.gettempdir()) / "fily-mise-a-jour"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    return d
