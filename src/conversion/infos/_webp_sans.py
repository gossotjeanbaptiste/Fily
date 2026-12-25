def _webp_sans(octets, exif):
    """WEBP avec cet Exif, sans son XMP."""
    morceaux, pos, fin_riff = [], 12, 8 + int.from_bytes(octets[4:8], "little")
    while pos + 8 <= min(len(octets), fin_riff):
        genre, taille = octets[pos:pos + 4], int.from_bytes(octets[pos + 4:pos + 8], "little")
        fin = pos + 8 + taille + taille % 2
        morceau = octets[pos:fin]
        if genre == b"VP8X":   # drapeaux : Exif 0x08, XMP 0x04
            morceau = morceau[:8] + bytes([morceau[8] & ~0x0C | (0x08 if exif else 0)]) + morceau[9:]
        if genre in (b"VP8X", b"VP8 ", b"VP8L", b"ALPH", b"ANIM", b"ANMF", b"ICCP"):
            morceaux.append(morceau)
        pos = fin
    # sans VP8X, le fichier n'avait pas d'Exif : rien à lui remettre
    if exif and morceaux and morceaux[0][:4] == b"VP8X":
        morceaux.append(b"EXIF" + len(exif).to_bytes(4, "little") + exif + b"\0" * (len(exif) % 2))
    corps = b"WEBP" + b"".join(morceaux)
    return b"RIFF" + len(corps).to_bytes(4, "little") + corps
