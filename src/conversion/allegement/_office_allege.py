import io
import zipfile

from PIL import Image

from conversion import allegement

SORTES = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG"}


def _office_allege(source, cote, qualite, progression):
    """(octets du document, nombre d'images refaites). Chaque image garde son nom et son format : rien d'autre à corriger
    dans le document. qualite None : seulement mieux compressé, sans perte."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(source) as lu, zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as ecrit:
        def refaire(entree):
            """Octets de l'image allégée, ou None si l'entrée reste comme elle est."""
            octets, sorte = lu.read(entree), SORTES[entree.filename.rpartition(".")[2].lower()]
            try:
                with Image.open(io.BytesIO(octets)) as im:
                    if im.format == sorte and im.mode != "CMYK" and getattr(im, "n_frames", 1) == 1:
                        nouveaux = allegement._recompresser(im, cote, qualite, sorte)
                        return nouveaux if len(nouveaux) < len(octets) else None
            except Exception:   # image abîmée ou d'un genre rare : elle reste comme elle est
                pass

        candidates = [e for e in lu.infolist() if e.filename.rpartition(".")[2].lower() in SORTES and e.file_size > 10_000] if qualite else []
        nouvelles = {e.filename: o for e, o in zip(candidates, allegement._en_parallele(refaire, candidates, progression)) if o}
        for entree in lu.infolist():
            # OpenDocument veut « mimetype » en premier et non compressé ; l'ordre du fichier est gardé
            ecrit.writestr(zipfile.ZipInfo(entree.filename, entree.date_time), nouvelles.get(entree.filename) or lu.read(entree),
                           zipfile.ZIP_STORED if entree.filename == "mimetype" else zipfile.ZIP_DEFLATED, 9)
    return tampon.getvalue(), len(nouvelles)
