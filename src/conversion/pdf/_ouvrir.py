import pypdfium2

import conversion
from conversion import pdf


def _ouvrir(source, mot_de_passe=None):
    """Le PDF ouvert par pdfium, ou une erreur claire s'il est protégé par un mot de passe ou endommagé."""
    try:
        with pdf.VERROU:
            doc = pypdfium2.PdfDocument(str(source), password=mot_de_passe or None)
            doc.init_forms()   # sans cela, les champs remplis d'un formulaire manquent sur les images
            return doc
    except pypdfium2.PdfiumError as e:
        if "password" in str(e).lower():
            raise pdf._Protege("Mot de passe incorrect." if mot_de_passe else "Ce PDF est protégé par un mot de passe.") from e
        raise conversion.ErreurConversion("PDF illisible ou endommagé.") from e
