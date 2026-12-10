def _colonnes(lignes):
    """Toutes les colonnes rencontrées, dans l'ordre d'apparition."""
    cols = {}
    for ligne in lignes:
        cols.update(dict.fromkeys(ligne))
    return list(cols)
