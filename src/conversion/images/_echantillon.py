from PIL import Image


def _echantillon(im, carreau=340):
    """Neuf carreaux pris un peu partout dans une grande image (1 mégapixel en tout), pour prévoir son poids sans la
    compresser en entier ; une petite image est rendue telle quelle."""
    l, h = im.size
    if l * h < 4_000_000 or min(l, h) < 3 * carreau:
        return im
    mosaique = Image.new(im.mode, (3 * carreau, 3 * carreau))
    for i in range(3):
        for j in range(3):
            x, y = (l - carreau) * i // 2, (h - carreau) * j // 2
            mosaique.paste(im.crop((x, y, x + carreau, y + carreau)), (i * carreau, j * carreau))
    return mosaique
