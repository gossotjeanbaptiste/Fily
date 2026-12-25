import io

from conversion import documents


def _poser_texte(page, blocs):
    """Écrit les blocs (places de 0 à 1 dans la page, depuis le haut) sur une page de pypdf, en texte invisible :
    l'image ne change pas, mais on peut chercher, sélectionner et copier."""
    from pypdf import PdfReader, Transformation
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfgen import canvas
    documents._polices_pdf()
    police = "FilyTexte0" if "FilyTexte0" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
    if page.rotation:   # page tournée par une simple note : son contenu est tourné pour de bon, comme on la voit
        page.transfer_rotation_to_content()
    cadre = page.cropbox
    largeur, hauteur = float(cadre.width), float(cadre.height)
    calque = io.BytesIO()
    c = canvas.Canvas(calque, pagesize=(largeur, hauteur))
    for x, y, l, h, texte in blocs:
        corps = max(1, h * hauteur)
        ligne = c.beginText(x * largeur, (1 - y - h * 0.8) * hauteur)
        ligne.setFont(police, corps)
        ligne.setTextRenderMode(3)
        ligne.setHorizScale(100 * l * largeur / max(1, pdfmetrics.stringWidth(texte, police, corps)))
        ligne.textOut(texte)
        c.drawText(ligne)
    c.showPage()
    c.save()
    page.merge_transformed_page(PdfReader(calque).pages[0], Transformation().translate(float(cadre.left), float(cadre.bottom)))
