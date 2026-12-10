import re


def empreinte_attendue(texte):
    """Empreinte SHA-256 lue dans un fichier .sha256 (« <64 hex>  nom.msi »)."""
    m = re.search(r"\b[0-9a-fA-F]{64}\b", texte or "")
    return m.group(0).lower() if m else None
