from PIL import Image


def _cacher(im, zone, flou):
    """Cache un rectangle (x, y, largeur, hauteur) de im, modifiée : en noir opaque, ou flouté."""
    x, y, largeur, hauteur = zone
    if not flou:
        im.paste((0, 0, 0, 255), (x, y, x + largeur, y + hauteur))
        return
    # réduite à quelques couleurs moyennes puis agrandie : un simple flou se calcule à l'envers, pas des pixels perdus
    pas = max(8, min(largeur, hauteur) / 2)
    morceau = im.crop((x, y, x + largeur, y + hauteur))
    petit = morceau.resize((max(1, round(largeur / pas)), max(1, round(hauteur / pas))), Image.Resampling.BOX)
    im.paste(petit.resize(morceau.size, Image.Resampling.BICUBIC), (x, y))
