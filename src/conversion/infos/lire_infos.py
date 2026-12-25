from PIL import UnidentifiedImageError

import conversion
import formats
from conversion import infos, pdf


def lire_infos(source):
    """Infos cachées d'une photo ou d'un PDF : ([{cle, nom, valeur}], remarque sur ce que la copie perdrait, ou vide)."""
    remarque = ""
    try:
        if formats.extension(source.name) == "pdf":
            pdf._fermer(pdf._ouvrir(source))   # erreur claire s'il est protégé ou endommagé
            from pypdf import PdfReader
            with PdfReader(str(source)) as lu:
                if lu.is_encrypted:
                    raise conversion.ErreurConversion("Ce PDF est protégé : enlevez d'abord sa protection avec la page PDF.")
                trouve = infos._lire_pdf(lu)
                if pdf._signe(lu):
                    remarque = "Ce PDF est signé : la copie n'aura plus de signature valable."
        else:
            _, trouve, ailleurs = infos._lire_image(source)
            for sorte, valeurs in ailleurs.items():
                trouve.setdefault(sorte, []).extend(valeurs)
            if formats.extension(source.name) in ("jpg", "jpeg") and infos._jpeg_sans(source.read_bytes(), None)[1] > 1000:
                remarque = "Une vidéo ou une image HDR est cachée à la suite de cette photo : la copie ne l'aura pas."
    except UnidentifiedImageError as e:   # une OSError, mais pas un souci de disque
        raise conversion.ErreurConversion("Les infos de ce fichier sont illisibles.") from e
    except (conversion.ErreurConversion, MemoryError, OSError):
        raise
    except Exception as e:   # Pillow et pypdf lèvent de tout sur un fichier bancal
        raise conversion.ErreurConversion("Les infos de ce fichier sont illisibles.") from e
    liste = []
    for cle, nom in infos.NOMS.items():
        valeurs = trouve.get(cle, [])
        if cle == "date":   # 2026:08:14 16:42:00 (Exif) et 2026-08-14T16:42:00+02:00 (XMP) : la même
            valeurs = [f"{v[:10].replace(':', '-')} {v[11:16]}".strip() for v in valeurs]
        valeurs = list(dict.fromkeys(valeurs))   # la même info est souvent écrite à plusieurs endroits
        if valeurs:
            texte = ", ".join(valeurs)
            liste.append({"cle": cle, "nom": nom, "valeur": texte if len(texte) <= 200 else texte[:200] + "…"})
    return liste, remarque
