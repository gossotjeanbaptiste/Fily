import html

import conversion
from conversion import documents


def ecrire_pdf(fragment, titre, sortie):
    from xhtml2pdf import pisa
    page = (f'<html><head><meta charset="utf-8"><title>{html.escape(titre)}</title><style>{documents.STYLE_PDF}</style>'
            f"</head><body>{documents._images_en_texte(fragment)}</body></html>")
    with open(sortie, "wb") as f:
        resultat = pisa.CreatePDF(page, dest=f, encoding="utf-8", link_callback=documents._lien_local_seulement)
    if resultat.err:
        raise conversion.ErreurConversion("Impossible de créer le PDF à partir de ce document.")
