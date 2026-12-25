import conversion
from conversion import documents, pdf


def convertir_pdf(source, sortie, cible, progression):
    """PDF -> PNG, JPG ou WEBP (une image par page, un .zip au-delà d'une page), TXT ou DOCX (texte et paragraphes,
    sans la mise en page). Renvoie le chemin produit."""
    doc = pdf._ouvrir(source)
    try:
        if cible in ("png", "jpg", "webp"):
            return pdf._pages_en_images(doc, sortie, cible, progression)
        textes = pdf._texte_des_pages(doc, progression)
    finally:
        pdf._fermer(doc)
    if not any(textes):
        raise conversion.ErreurConversion("Ce PDF ne contient pas de texte (sans doute un scan) : convertissez-le en image.")
    if cible == "txt":
        sortie.write_text("\n\n".join(textes) + "\n", encoding="utf-8")
    else:
        documents.ecrire_docx(pdf._en_html(textes), source.stem, sortie)
    return sortie
