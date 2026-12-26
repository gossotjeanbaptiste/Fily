import io

from conversion import pdf


def _poser_signature(page, image, x, y, l, h, tour):  # noqa: E741
    """Pose l'image d'une signature sur une page pypdf. x, y, l, h : en parts de la page telle qu'on la voyait en la signant,
    depuis le haut à gauche ; tour : la rotation qu'elle avait alors, en plus de la sienne."""
    from pypdf import PdfReader, Transformation
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    cadre, rotation = page.cropbox, (page.rotation + tour) % 360
    # le même rectangle sur la page couchée comme elle est écrite, depuis le bas à gauche
    gauche, bas, largeur, hauteur = {0: (x, 1 - y - h, l, h), 90: (y, x, h, l), 180: (1 - x - l, y, l, h), 270: (1 - y - h, 1 - x - l, h, l)}[rotation]
    calque = io.BytesIO()
    c = canvas.Canvas(calque, pagesize=(float(cadre.width), float(cadre.height)))
    c.drawImage(ImageReader(pdf.lire_signature(image).rotate(rotation, expand=True)), gauche * float(cadre.width), bas * float(cadre.height),
                largeur * float(cadre.width), hauteur * float(cadre.height), mask="auto")
    c.save()
    page.merge_transformed_page(PdfReader(calque).pages[0], Transformation().translate(float(cadre.left), float(cadre.bottom)))
