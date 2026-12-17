import re


def _images_en_texte(fragment):
    """Remplace les images par leur texte alternatif : seul le .md est reçu (les images à côté ne le sont pas) et
    une image en ligne serait téléchargée sur Internet, ce que Fily ne fait jamais."""
    def texte(m):
        alt = re.search(r'alt="([^"]*)"', m[0], re.I)
        return f"<em>[image : {alt[1]}]</em>" if alt and alt[1] else "<em>[image]</em>"
    return re.sub(r"<img\b[^>]*>", texte, fragment, flags=re.I)
