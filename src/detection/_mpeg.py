def _mpeg(debut, fin):
    """Flux audio sans en-tête : synchro MPEG (11 bits à 1). Couche 00 = AAC (ADTS), sinon MP3."""
    if len(debut) < 4 or debut[0] != 0xFF or debut[1] & 0xE0 != 0xE0:
        return None
    return "aac" if debut[1] & 0x06 == 0 else "mp3"
