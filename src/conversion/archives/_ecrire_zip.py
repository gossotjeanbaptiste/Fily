import shutil
import time
import zipfile


def _ecrire_zip(entrees, sortie):
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, date, taille, f in entrees:
            quand = time.localtime(min(max(date, 315619200), 4354732800))[:6]   # un ZIP ne connaît que 1980 à 2107
            info = zipfile.ZipInfo(nom if f else f"{nom}/", quand)
            info.compress_type, info.file_size = zipfile.ZIP_DEFLATED, taille   # taille : au-delà de 4 Go, passe en ZIP64
            if f:
                with z.open(info, "w") as g:
                    shutil.copyfileobj(f, g, 1 << 20)
            else:
                z.writestr(info, b"")
