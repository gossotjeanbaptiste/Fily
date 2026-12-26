from PIL import Image, ImageDraw

from conversion import filigrane


def _motif(cote, texte, logo, position, opacite, taille):
    """Le texte ou le logo, seul sur du transparent, à la taille voulue pour une page dont le petit côté fait cote pixels."""
    if logo:
        with Image.open(logo) as im:
            motif = im.convert("RGBA")
        largeur = max(1, round(cote * taille / 25))
        motif = motif.resize((largeur, max(1, round(motif.height * largeur / motif.width))), Image.Resampling.LANCZOS)
    else:
        corps = max(4, round(cote * taille / 100))
        police, bord = filigrane._police(texte, corps), max(1, corps // 16)   # bord clair : le texte se lit aussi sur une photo sombre
        g, h, d, b = police.getbbox(texte, stroke_width=bord)
        motif = Image.new("RGBA", (max(1, round(d - g)), max(1, round(b - h))), (255, 255, 255, 0))
        ImageDraw.Draw(motif).text((-g, -h), texte, font=police, fill=(45, 45, 45, 255), stroke_width=bord, stroke_fill=(255, 255, 255, 255))
        if position != "coin":
            motif = motif.rotate(filigrane.PENTE, Image.Resampling.BICUBIC, expand=True)
    motif.putalpha(motif.getchannel("A").point(lambda a: round(a * opacite / 100)))
    return motif
