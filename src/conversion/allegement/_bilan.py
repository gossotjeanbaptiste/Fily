def _bilan(genre, ext, **reste):
    """Ce que la page raconte du résultat, pour un fichier laissé tel quel ; à compléter s'il a changé.
    apercu : la page peut montrer l'avant et l'après."""
    return {"genre": genre, "format": ext, "format_avant": ext, "intacte": True, "apercu": False, **reste}
