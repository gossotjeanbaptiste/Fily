from conversion import images


def _adapter(im, cible):
    """L'image dans un mode de couleurs que la sortie accepte : 8 bits, et sans transparence pour JPG, BMP et PDF."""
    if im.mode.startswith("I;16"):   # gris 16 bits : Pillow couperait tout ce qui dépasse 255, l'image sortirait blanche
        import numpy
        im = images._depuis_tableau(numpy.asarray(im))
    if cible in ("jpg", "bmp", "pdf") and im.mode != "RGB":
        return images._aplatir(im)
    return im if im.mode in ("RGB", "RGBA", "L", "LA", "P", "1") else im.convert("RGBA")
