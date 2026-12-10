def _mpeg(debut, fin):
    """Flux audio sans en-tête : synchro MPEG (11 bits à 1). Couche 00 = AAC (ADTS), sinon MP3.
    Les valeurs interdites (débit ou fréquence « réservés ») écartent les faux positifs."""
    if len(debut) < 4 or debut[0] != 0xFF or debut[1] & 0xE0 != 0xE0:
        return None
    if debut[1] & 0x06 == 0:  # ADTS : fréquence 0 à 12
        return "aac" if (debut[2] >> 2) & 0x0F <= 12 else None
    if debut[2] >> 4 == 0x0F or (debut[2] >> 2) & 0x03 == 0x03 or debut[1] & 0x18 == 0x08:
        return None
    return "mp3"
