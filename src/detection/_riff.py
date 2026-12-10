def _riff(debut, fin):
    """Conteneur RIFF : le type est écrit à l'octet 8 (WEBP, WAVE, « AVI »)."""
    return {b"WEBP": "webp", b"WAVE": "wav", b"AVI ": "avi"}.get(debut[8:12])
