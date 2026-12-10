import formats
from conversion import documents


def convertir_document(source, sortie, cible):
    """Markdown ou texte brut -> page HTML (avec son style), PDF ou Word."""
    texte = documents._lire_texte(source)
    fragment = documents._en_html(texte, formats.extension(source.name))
    titre = documents._titre(texte, source.stem)
    {"html": documents.ecrire_html, "pdf": documents.ecrire_pdf, "docx": documents.ecrire_docx}[cible](fragment, titre, sortie)
