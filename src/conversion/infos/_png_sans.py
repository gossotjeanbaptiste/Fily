import zlib


def _png_sans(octets, exif):
    """PNG avec cet Exif, sans ses textes ni ses dates."""
    morceaux, pos = [octets[:8]], 8
    while pos + 12 <= len(octets):
        genre, fin = octets[pos + 4:pos + 8], pos + 12 + int.from_bytes(octets[pos:pos + 4], "big")
        # gardés : ce qui dessine l'image (majuscule), et parmi les autres ceux qui changent son aspect ou son animation
        if genre[:1].isupper() or genre in (b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"cICP", b"mDCV", b"cLLI", b"sBIT", b"bKGD", b"pHYs",
                                            b"acTL", b"fcTL", b"fdAT"):
            morceaux.append(octets[pos:fin])
        if genre == b"IHDR" and exif:
            morceaux.append(len(exif).to_bytes(4, "big") + b"eXIf" + exif + zlib.crc32(b"eXIf" + exif).to_bytes(4, "big"))
        pos = fin
        if genre == b"IEND":   # ce qui suit n'est pas l'image
            break
    return b"".join(morceaux)
