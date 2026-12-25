import formats
from conversion import allegement


def refus(ext):
    """Pourquoi un fichier de ce format ne s'allège pas, ou None s'il s'allège."""
    if formats.famille(ext) in allegement.ACCEPTES or ext in allegement.OFFICE or ext in ("pdf", "stl"):
        return None
    if ext in allegement.TEXTES:
        return "Un texte ne peut pas être allégé sans en retirer : il est laissé tel quel."
    return f"Fily ne sait pas alléger un fichier {ext.upper()}."
