import formats


def cibles(ext):
    """Formats de sortie possibles pour une extension d'entrée, sans le format d'origine."""
    meme = formats.SYNONYMES.get(ext, ext)
    return [c for c in formats.SORTIES.get(formats.famille(ext), []) + formats.PAR_LIBREOFFICE.get(ext, []) if c != meme]
