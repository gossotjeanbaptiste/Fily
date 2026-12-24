from PIL import Image, ImageOps

import conversion
from conversion import images

FORMATS_PIL = {"jpg": "JPEG", "tiff": "TIFF", "ico": "ICO", "avif": "AVIF"}


def convertir_image(source, sortie, cible):
    try:
        im = images._ouvrir(source)
        im.load()
    except Exception as e:
        raise conversion.ErreurConversion("Image illisible ou endommagée.") from e
    # MPO : photo de téléphone, suivie d'images de service (relief, HDR) ; ce n'est pas une animation
    animee = getattr(im, "n_frames", 1) > 1 and im.format != "MPO"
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
    if animee and cible in ("gif", "webp"):
        options["save_all"] = True
    im.save(sortie, FORMATS_PIL.get(cible, cible.upper()), **options)
