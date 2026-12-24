from datetime import date, datetime


def _valeur_ods(cellule, O, X):
    """Valeur d'une cellule OpenDocument : nombre, date, booléen ou texte (paragraphes joints par un retour à la ligne)."""
    genre = cellule.get(f"{O}value-type")
    if genre in ("float", "percentage", "currency"):
        nombre = float(cellule.get(f"{O}value"))
        return int(nombre) if nombre.is_integer() else nombre
    if genre == "date":
        texte = cellule.get(f"{O}date-value")
        return datetime.fromisoformat(texte) if "T" in texte else date.fromisoformat(texte)
    if genre == "boolean":
        return cellule.get(f"{O}boolean-value") == "true"
    paragraphes = ["".join(p.itertext()) for p in cellule.findall(f"{X}p")]   # pas ceux d'un commentaire
    return "\n".join(paragraphes) if paragraphes else None
