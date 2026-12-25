import formats
from conversion import documents


def convertir_document(source, sortie, cible):
    """Markdown, texte brut, page HTML, Word ou livre EPUB -> page HTML (avec son style), PDF, Word, Markdown ou texte brut.
    Tout passe par un morceau de HTML : chaque format se lit en HTML, et chaque sortie s'écrit depuis le HTML."""
    ext = formats.SYNONYMES.get(formats.extension(source.name), formats.extension(source.name))
    if ext == "html":
        fragment, titre = documents._lire_html(source)
    elif ext == "docx":
        fragment, titre = documents._lire_docx(source)
    elif ext == "epub":
        fragment, titre = documents._lire_epub(source)
    elif ext == "txt" and cible == "md":   # le texte brut est déjà du Markdown valable : rien à interpréter
        sortie.write_text(documents._lire_texte(source), encoding="utf-8")
        return
    else:
        texte = documents._lire_texte(source)
        fragment, titre = documents._en_html(texte, ext), documents._titre(texte, source.stem)
    {"html": documents.ecrire_html, "pdf": documents.ecrire_pdf, "docx": documents.ecrire_docx,
     "md": documents.ecrire_markdown, "txt": documents.ecrire_texte}[cible](fragment, titre, sortie)
