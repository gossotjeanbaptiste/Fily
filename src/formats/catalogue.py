import formats


def catalogue():
    """Ce que l'interface affiche : pour chaque famille, extensions acceptées et sorties."""
    sorties = {f: formats.SORTIES[f] + [c for e in entrees for c in formats.PAR_LIBREOFFICE.get(e, [])] for f, entrees in formats.ENTREES.items()}
    return {f: {"in": sorted(formats.ENTREES[f]), "out": list(dict.fromkeys(sorties[f]))} for f in formats.ENTREES}
