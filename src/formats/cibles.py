import formats


def cibles(ext):
    """Formats de sortie possibles pour une extension d'entrée, sans le format d'origine."""
    meme = formats.SYNONYMES.get(ext, ext)
    sorties = [c for c in formats.SORTIES.get(formats.famille(ext), []) + formats.PAR_LIBREOFFICE.get(ext, []) if c != meme]
    if meme in ("yaml", "toml", "xml"):   # JSON proposé en premier : lui seul garde tout, un tableau demande une liste
        sorties.sort(key=lambda c: c != "json")
    return sorties
