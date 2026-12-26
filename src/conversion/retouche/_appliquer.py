from PIL import Image, ImageOps

from conversion import retouche


def _appliquer(im, tours, miroir, cadre, zones, flou, largeur):
    """im (RGBA) retouchée, dans cet ordre : miroir, quarts de tour à droite, zones cachées, recadrage, taille. cadre et zones,
    (x, y, largeur, hauteur) en pixels, se lisent sur l'image déjà tournée, celle que la page montre."""
    if miroir:
        im = ImageOps.mirror(im)
    if tours:
        im = im.transpose({1: Image.Transpose.ROTATE_270, 2: Image.Transpose.ROTATE_180, 3: Image.Transpose.ROTATE_90}[tours])   # Pillow tourne à gauche
    for zone in zones:
        retouche._cacher(im, zone, flou)
    x, y, l, h = cadre
    im = im.crop((x, y, x + l, y + h))
    return im if largeur == l else im.resize((largeur, max(1, round(h * largeur / l))), Image.Resampling.LANCZOS)
