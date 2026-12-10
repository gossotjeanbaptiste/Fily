def _ebml(debut, fin):
    """Conteneur Matroska/WebM : le « DocType » écrit dans l'en-tête les départage."""
    return "webm" if b"webm" in debut[:4096] else "mkv"
