import time
import zipfile

import conversion
from conversion import archives


def _lire_zip(source, dossier):
    """Entrées d'un ZIP : (nom, date, taille, fichier ouvert), None à la place du fichier pour un dossier."""
    with zipfile.ZipFile(source) as z:
        for i in z.infolist():
            if i.flag_bits & 1:
                raise conversion.ErreurConversion(archives.PROTEGEE)
            try:
                date = time.mktime((*i.date_time, 0, 0, -1))
            except (ValueError, OverflowError):   # date absente (mois 0)
                date = 0
            if i.is_dir():
                yield i.filename, date, 0, None
            else:
                with z.open(i) as f:
                    yield i.filename, date, i.file_size, f
