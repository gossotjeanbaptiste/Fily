import tempfile
from pathlib import Path

import conversion
from conversion import archives


def _lire_7z(source, dossier):
    """Entrées d'un 7Z, comme _lire_zip. Ses fichiers sont compressés ensemble : il est d'abord extrait dans dossier."""
    import py7zr
    with tempfile.TemporaryDirectory(dir=dossier, ignore_cleanup_errors=True) as tmp:
        with py7zr.SevenZipFile(source) as z:
            if z.needs_password():
                raise conversion.ErreurConversion(archives.PROTEGEE)
            for nom in z.getnames():
                archives._nom_sur(nom)
            z.extractall(tmp)
        for chemin in sorted(Path(tmp).rglob("*")):
            nom, infos = chemin.relative_to(tmp).as_posix(), chemin.stat()
            if chemin.is_dir():
                yield nom, infos.st_mtime, 0, None
            else:
                with open(chemin, "rb") as f:
                    yield nom, infos.st_mtime, infos.st_size, f
