from PIL import Image

import conversion
from conversion import images

FORMATS_PIL = {"jpg": "JPEG", "tiff": "TIFF", "ico": "ICO", "avif": "AVIF"}


def convertir_image(source, sortie, cible):
    try:
        im = images._ouvrir(source)
        im.load()
    except Exception as e:
        raise conversion.ErreurConversion("Image illisible ou endommagée.") from e
    animee = getattr(im, "n_frames", 1) > 1
    if cible in ("jpg", "bmp", "pdf") and im.mode != "RGB":
        im = images._aplatir(im)
    elif im.mode not in ("RGB", "RGBA", "L", "LA", "P", "1"):
        im = im.convert("RGBA")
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
