from html import escape


def _en_html(textes):
    """Texte des pages en morceau de HTML pour l'écriture Word : un paragraphe par ligne, un trait entre les pages."""
    return "<hr>".join("".join(f"<p>{escape(l)}</p>" for l in t.split("\n") if l.strip()) for t in textes)
