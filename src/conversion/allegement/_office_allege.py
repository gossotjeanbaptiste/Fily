import io
import zipfile

from PIL import Image

from conversion import allegement

SORTES = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG"}


def _office_allege(source, cote, qualite, progression):
    """(octets du document, nombre d'images refaites). Chaque image garde son nom et son format : rien d'autre à corriger
    dans le document. qualite None : seulement mieux compressé, sans perte."""
    tampon, refaites = io.BytesIO(), 0
    with zipfile.ZipFile(source) as lu, zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as ecrit:
        for entree in lu.infolist():
            octets, sorte = lu.read(entree), SORTES.get(entree.filename.rpartition(".")[2].lower())
            if qualite and sorte and len(octets) > 10_000:
                progression(None)
                try:
                    with Image.open(io.BytesIO(octets)) as im:
                        if im.format == sorte and im.mode != "CMYK" and getattr(im, "n_frames", 1) == 1:
                            nouveaux = allegement._recompresser(im, cote, qualite, sorte)
                            if len(nouveaux) < len(octets):
                                octets, refaites = nouveaux, refaites + 1
                except Exception:   # image abîmée ou d'un genre rare : elle reste comme elle est
                    pass
            # OpenDocument veut « mimetype » en premier et non compressé ; l'ordre du fichier est gardé
            ecrit.writestr(zipfile.ZipInfo(entree.filename, entree.date_time), octets,
                           zipfile.ZIP_STORED if entree.filename == "mimetype" else zipfile.ZIP_DEFLATED, 9)
    return tampon.getvalue(), refaites
