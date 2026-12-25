from PIL import UnidentifiedImageError

import conversion
import formats
from conversion import infos


def retirer_infos(source, dossier, progression, garder):
    """Copie de la photo ou du PDF sans ses infos cachées, sauf les sortes de garder. Relue avant d'être donnée : si une
    info à retirer y est encore, aucune copie ne sort. Renvoie le chemin produit."""
    ext = formats.extension(source.name)
    sortie = dossier / f"sans-infos.{ext}"
    progression(None)
    try:
        if ext == "pdf":
            from pypdf import PdfReader
            with PdfReader(str(source)) as lu:
                infos._pdf_sans(lu, sortie, garder)
        else:
            exif, _, ailleurs = infos._lire_image(source)
            neuf, octets = infos._nouvel_exif(exif, ailleurs, garder), source.read_bytes()
            sortie.write_bytes(infos._jpeg_sans(octets, neuf)[0] if ext in ("jpg", "jpeg") else
                               {"png": infos._png_sans, "webp": infos._webp_sans}.get(ext, infos._heif_sans)(octets, neuf))
        reste = {i["cle"] for i in infos.lire_infos(sortie)[0]} - set(garder)
    except UnidentifiedImageError as e:   # une OSError, mais pas un souci de disque
        raise conversion.ErreurConversion("Ce fichier est abîmé : Fily ne peut pas en faire une copie sûre.") from e
    except (conversion.ErreurConversion, MemoryError, OSError):
        raise
    except Exception as e:
        raise conversion.ErreurConversion("Ce fichier est abîmé : Fily ne peut pas en faire une copie sûre.") from e
    if reste:
        sortie.unlink()
        raise conversion.ErreurConversion("Certaines infos n'ont pas pu être retirées : aucune copie n'a été créée.")
    return sortie
