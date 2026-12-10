import re


def _titre(texte, defaut):
    """Premier titre Markdown (« # Titre »), sinon le nom du fichier."""
    m = re.search(r"^#\s+(.+?)\s*#*\s*$", texte, re.M)
    return m[1] if m else defaut
