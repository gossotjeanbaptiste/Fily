import math

from PIL import Image

from conversion import filigrane


def _poser(toile, position, **reglages):
    """Pose le filigrane sur toile (une image RGBA, modifiée). Tout est proportionnel au petit côté : le même réglage donne
    le même rendu sur l'aperçu et sur le fichier entier."""
    largeur, hauteur = toile.size
    cote = min(toile.size)
    motif = filigrane._motif(cote, position=position, **reglages)
    marge = round(cote * .04)

    def coller(x, y):   # la partie qui dépasse de la toile est coupée
        x, y = round(x), round(y)
        g, h, d, b = max(0, -x), max(0, -y), min(motif.width, largeur - x), min(motif.height, hauteur - y)
        if g < d and h < b:
            toile.alpha_composite(motif, (x + g, y + h), (g, h, d, b))

    if position != "partout":   # un texte trop long est réduit pour tenir en entier
        motif.thumbnail((max(1, largeur - 2 * marge), max(1, hauteur - 2 * marge)), Image.Resampling.LANCZOS)
        if position == "centre":
            coller((largeur - motif.width) / 2, (hauteur - motif.height) / 2)
        else:
            coller(largeur - motif.width - marge, hauteur - motif.height - marge)
        return
    # rangées penchées comme le texte, une sur deux décalée ; le motif redressé fait long sur haut
    angle = 0 if reglages["logo"] else math.radians(filigrane.PENTE)
    cos, sin = math.cos(angle), math.sin(angle)
    haut = (motif.height * cos - motif.width * sin) / math.cos(2 * angle)
    long = (motif.width * cos - motif.height * sin) / math.cos(2 * angle)
    pas_x, pas_y = max(long, 1) + 2 * marge, max(haut, 1) * (1.5 if reglages["logo"] else 3) + marge
    portee = math.hypot(largeur, hauteur) / 2
    for j in range(-math.ceil(portee / pas_y) - 1, math.ceil(portee / pas_y) + 2):
        for i in range(-math.ceil(portee / pas_x) - 1, math.ceil(portee / pas_x) + 2):
            x, y = (i + j % 2 / 2) * pas_x, j * pas_y
            coller(largeur / 2 + x * cos + y * sin - motif.width / 2, hauteur / 2 - x * sin + y * cos - motif.height / 2)
