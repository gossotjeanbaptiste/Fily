import functools
import io

from PIL import Image

import conversion
from conversion import filigrane


def _sur_pdf(source, sortie, progression, **reglages):
    """Copie du PDF avec le filigrane par-dessus chaque page ; le texte, les liens et les formulaires restent.
    sortie : chemin sans extension ; renvoie le chemin écrit."""
    from pypdf import PdfReader, PdfWriter, Transformation
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    @functools.lru_cache(maxsize=16)   # des pages de même taille partagent le même calque, écrit une seule fois
    def calque(largeur, hauteur, rotation):
        vue = (hauteur, largeur) if rotation % 180 else (largeur, hauteur)   # la page telle qu'on la voit
        echelle = min(filigrane.COTE_CALQUE / min(vue), 5000 / max(vue))
        toile = Image.new("RGBA", [max(1, round(c * echelle)) for c in vue], (255, 255, 255, 0))
        filigrane._poser(toile, **reglages)
        page = io.BytesIO()
        c = canvas.Canvas(page, pagesize=(largeur, hauteur))
        c.drawImage(ImageReader(toile.rotate(rotation, expand=True)), 0, 0, largeur, hauteur, mask="auto")
        c.save()
        return PdfReader(page).pages[0]

    try:
        with PdfReader(str(source)) as lu:
            neuf = PdfWriter(clone_from=lu)   # sans with : pypdf y viderait les pages reprises
            for i, page in enumerate(neuf.pages):
                progression(i / len(neuf.pages))
                cadre = page.cropbox
                fond = calque(round(float(cadre.width), 2), round(float(cadre.height), 2), page.rotation % 360)
                page.merge_transformed_page(fond, Transformation().translate(float(cadre.left), float(cadre.bottom)))
            sortie = sortie.with_name(f"{sortie.name}.pdf")
            neuf.write(str(sortie))
            return sortie
    except (conversion.ErreurConversion, MemoryError, OSError):
        raise
    except Exception as e:   # pypdf lève de tout sur un PDF bancal
        raise conversion.ErreurConversion("Ce PDF est abîmé : Fily ne peut pas réécrire ses pages.") from e
