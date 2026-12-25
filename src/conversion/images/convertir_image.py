from PIL import Image, ImageOps

import conversion
from conversion import images

FORMATS_PIL = {"jpg": "JPEG", "tiff": "TIFF", "ico": "ICO", "avif": "AVIF"}


def convertir_image(source, sortie, cible, fond=False, progression=lambda fraction: None):
    """fond : enlever le fond (transparent, ou blanc en JPG, BMP et PDF)."""
    try:
        im = images._ouvrir(source)
        im.load()
    except Image.DecompressionBombError as e:
        raise conversion.ErreurConversion("Image trop grande : 300 millions de pixels au plus.") from e
    except Exception as e:
        raise conversion.ErreurConversion("Image illisible ou endommagée.") from e
    if max(im.size) > images.COTE_MAX.get(cible, max(im.size)):
        raise conversion.ErreurConversion(f"Image trop grande pour le {cible.upper()} : {images.COTE_MAX[cible]} pixels de côté au plus. "
                                          "Choisissez le PNG ou le TIFF.")
    # MPO : photo de téléphone, suivie d'images de service (relief, HDR) ; ce n'est pas une animation
    animee = getattr(im, "n_frames", 1) > 1 and im.format != "MPO"
    if fond and animee and cible in ("gif", "webp", "pdf"):   # les autres sorties ne gardent que la première image
        raise conversion.ErreurConversion("Enlever le fond ne marche que sur une image fixe. Choisissez le PNG pour la première image.")
    if animee and cible == "pdf" and im.format == "TIFF":   # document scanné : toutes ses pages, une à la fois en mémoire
        for i in range(im.n_frames):
            im.seek(i)
            images._adapter(im, cible).save(sortie, "PDF", append=i > 0)
        return
    if not animee:   # un téléphone enregistre la photo couchée, avec une note qui dit comment la tourner
        try:
            ImageOps.exif_transpose(im, in_place=True)
        except Exception:   # note abîmée : la photo se convertit quand même, telle quelle
            pass
    profil, date = images._profil_et_date(im)
    if fond:
        im = images._enlever_fond(im, progression, sortie.parent)
    im = images._adapter(im, cible)
    if cible == "ico" and im.size[0] != im.size[1]:
        # une icône est carrée : Pillow écarte toute taille plus grande que le petit côté (48x32 donnait 32x21) ;
        # l'image est donc centrée sur un carré transparent, et garde toute sa définition
        cote = max(im.size)
        carre = Image.new("RGBA", (cote, cote), (0, 0, 0, 0))
        carre.paste(im.convert("RGBA"), ((cote - im.size[0]) // 2, (cote - im.size[1]) // 2))
        im = carre
    options = {"jpg": {"quality": 92}, "webp": {"quality": 90}, "avif": {"quality": 80},
               "ico": {"sizes": [(s, s) for s in (16, 32, 48, 64, 128, 256) if s <= max(im.size)] or [im.size]}}.get(cible, {})
    if cible in ("png", "jpg", "webp", "avif", "tiff"):
        # un profil ne vaut que pour ses couleurs : celui d'une image CMJN ou grise, devenue RVB, les fausserait
        gris = im.mode in ("L", "LA", "1") and cible in ("png", "tiff")
        options["icc_profile"] = profil if profil and profil[16:20] == (b"GRAY" if gris else b"RGB ") else None
        if date:
            options["exif"] = date
    if animee and cible in ("gif", "webp"):
        options["save_all"] = True
        durees = []   # celle de chaque image : Pillow donnerait à toutes celle de la première
        for i in range(im.n_frames):
            im.seek(i)
            im.load()
            durees.append(round(im.info.get("duration") or 0))
        im.seek(0)
        if any(durees):
            options["duration"] = durees
    im.save(sortie, FORMATS_PIL.get(cible, cible.upper()), **options)
