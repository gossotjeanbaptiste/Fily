from PIL import Image


def _aplatir(im):
    """Transparence -> fond blanc (JPG, BMP et PDF n'ont pas de canal alpha)."""
    im = im.convert("RGBA")
    fond = Image.new("RGB", im.size, "white")
    fond.paste(im, mask=im.getchannel("A"))
    return fond
