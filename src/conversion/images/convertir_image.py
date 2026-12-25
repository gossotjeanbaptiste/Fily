from PIL import Image

import conversion
from conversion import images


def convertir_image(source, sortie, cible, fond=False, progression=lambda fraction: None):
    """fond : enlever le fond (transparent, ou blanc en JPG, BMP et PDF)."""
    im, animee = images._charger(source)
    if max(im.size) > images.COTE_MAX.get(cible, max(im.size)):
        raise conversion.ErreurConversion(f"Image trop grande pour le {cible.upper()} : {images.COTE_MAX[cible]} pixels de côté au plus. "
                                          "Choisissez le PNG ou le TIFF.")
    if fond and animee and cible in ("gif", "webp", "pdf"):   # les autres sorties ne gardent que la première image
        raise conversion.ErreurConversion("Enlever le fond ne marche que sur une image fixe. Choisissez le PNG pour la première image.")
    if animee and cible == "pdf" and im.format == "TIFF":   # document scanné : toutes ses pages, une à la fois en mémoire
        for i in range(im.n_frames):
            im.seek(i)
            images._adapter(im, cible).save(sortie, "PDF", append=i > 0)
        return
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
    options.update(images._couleurs_et_date(im, cible, profil, date))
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
    im.save(sortie, images.FORMATS_PIL.get(cible, cible.upper()), **options)
