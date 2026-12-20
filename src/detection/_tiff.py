def _tiff(debut, fin):
    """Un TIFF, ou une photo RAW qui en a la forme : CR2 (Canon, « CR » à l'octet 8), DNG (balise DNGVersion), NEF ou
    ARW (appareil Nikon ou Sony, dont la première page renvoie vers l'image brute : balise SubIFDs)."""
    if debut[8:10] == b"CR":
        return "cr2"
    ordre = "little" if debut[:2] == b"II" else "big"
    nombre = lambda i, n: int.from_bytes(debut[i:i + n], ordre)
    ifd = nombre(4, 4)
    balises = {}
    for i in range(ifd + 2, ifd + 2 + 12 * nombre(ifd, 2), 12):   # entrées de 12 octets : balise, type, nombre, valeur
        if i + 12 > len(debut):
            break
        balises[nombre(i, 2)] = (nombre(i + 4, 4), i + 8)
    if 0xC612 in balises:
        return "dng"
    if 0x010F in balises and 0x014A in balises:   # Make, SubIFDs
        n, place = balises[0x010F]
        texte = debut[place:place + n] if n <= 4 else debut[nombre(place, 4):nombre(place, 4) + n]
        marque = texte.rstrip(b"\x00").upper()
        if marque.startswith(b"NIKON"):
            return "nef"
        if marque.startswith(b"SONY"):
            return "arw"
    return "tiff"
