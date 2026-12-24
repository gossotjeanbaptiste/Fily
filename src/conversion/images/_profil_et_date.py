from PIL import Image

DETAILS = 0x8769   # sous-ensemble Exif d'une photo


def _profil_et_date(im):
    """(profil de couleurs, Exif avec la seule date de prise de vue) d'une photo, None pour ce qui manque. Le reste n'est
    pas recopié, exprès : la position GPS ne suit pas dans le fichier converti."""
    garde = Image.Exif()
    try:
        exif = im.getexif()
        if 0x0132 in exif:   # DateTime
            garde[0x0132] = exif[0x0132]
        # DateTimeOriginal, DateTimeDigitized, et leurs décalages horaires
        dates = {t: v for t, v in exif.get_ifd(DETAILS).items() if t in (0x9003, 0x9004, 0x9010, 0x9011, 0x9012)}
        if dates:
            garde[DETAILS] = dates
        garde = garde.tobytes() if len(garde) else None
    except Exception:   # Exif abîmé : la photo se convertit sans sa date
        garde = None
    return im.info.get("icc_profile"), garde
