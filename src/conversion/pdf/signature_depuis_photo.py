import numpy as np
from PIL import Image, ImageFilter

import conversion
from conversion import images


def signature_depuis_photo(source):
    """La signature d'une photo ou d'un scan, en RGBA et rognée : l'encre reste, le papier devient transparent, même avec une
    ombre. Une image déjà transparente garde son fond."""
    im, _ = images._charger(source)
    with im:
        vue = images._adapter(im, "png").convert("RGBA")
    vue.thumbnail((1400, 1400), Image.Resampling.LANCZOS)
    if vue.getchannel("A").getextrema()[0] == 255:
        gris = vue.convert("L")
        # le papier autour de chaque point : le plus clair du voisinage, sur une image réduite où un trait ne pèse rien
        petit = gris.resize([max(1, c // 8) for c in gris.size], Image.Resampling.BOX)
        papier = petit.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5)).resize(gris.size, Image.Resampling.BICUBIC)
        part = np.asarray(gris, np.float32) / np.maximum(np.asarray(papier, np.float32), 1)
        vue.putalpha(Image.fromarray((np.clip((.82 - part) / .3, 0, 1) * 255).astype(np.uint8)))   # .82 : au-dessus, grain du papier
    cadre = vue.getchannel("A").point(lambda a: 255 * (a > 60)).getbbox()
    if not cadre:
        raise conversion.ErreurConversion("Aucune signature trouvée sur cette image : il faut une encre foncée sur un papier clair.")
    return vue.crop(cadre)
