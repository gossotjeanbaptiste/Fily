import formats


def catalogue():
    """Ce que l'interface affiche : pour chaque famille, extensions acceptées et sorties."""
    return {f: {"in": sorted(formats.ENTREES[f]), "out": formats.SORTIES[f]} for f in formats.ENTREES}
