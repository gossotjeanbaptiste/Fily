import conversion
from conversion import infos


def _heif_sans(octets, exif):
    """HEIC ou AVIF avec cet Exif, sans son XMP. Les infos sont écrasées sur place, à la même longueur : le fichier
    désigne ses images par leur position, rien ne doit bouger."""
    octets = bytearray(octets)

    def entier(pos, taille):
        return int.from_bytes(octets[pos:pos + taille], "big")

    genres, places = {}, {}
    boites = list(infos._boites(octets, 0, len(octets)))
    bout = boites[-1][3] if boites else 0
    if octets[bout + 4:bout + 8] not in (b"mdat", b"moov"):   # boîte coupée ou reste sans forme : illisible, mais ses infos se liraient encore
        del octets[bout:]
    for genre, debut, contenu, fin in boites:
        if genre not in (b"ftyp", b"meta", b"mdat", b"moov", b"free", b"skip"):   # vidéo d'une photo animée, ajouts d'une marque
            octets[debut + 4:debut + 8] = b"free"
            octets[contenu:fin] = bytes(fin - contenu)
        if genre != b"meta":
            continue
        for sous, _, c, f in infos._boites(octets, contenu + 4, fin):
            version = octets[c]
            if sous == b"iinf":   # la liste des éléments : numéro et genre
                for _, _, e, _ in infos._boites(octets, c + (6 if version == 0 else 8), f):
                    large = 4 if octets[e] == 3 else 2
                    genres[entier(e + 4, large)] = bytes(octets[e + 6 + large:e + 10 + large])
            elif sous == b"iloc":   # où ils sont
                tailles = octets[c + 4] >> 4, octets[c + 4] & 15, octets[c + 5] >> 4, octets[c + 5] & 15 if version else 0
                large = 4 if version == 2 else 2
                nombre, p = entier(c + 6, large), c + 6 + large
                for _ in range(nombre):
                    numero, p = entier(p, large), p + large
                    methode = 0
                    if version:
                        methode, p = entier(p, 2) & 15, p + 2
                    base, p = entier(p + 2, tailles[2]), p + 2 + tailles[2]
                    morceaux, p = entier(p, 2), p + 2
                    for _ in range(morceaux):
                        p += tailles[3]
                        places.setdefault(numero, []).append((methode, base + entier(p, tailles[0]), entier(p + tailles[0], tailles[1])))
                        p += tailles[0] + tailles[1]
    for numero, genre in genres.items():
        if genre not in (b"Exif", b"mime"):
            continue
        if len(places.get(numero, [])) != 1 or places[numero][0][0] != 0:
            raise conversion.ErreurConversion("Cette photo range ses infos d'une façon que Fily ne sait pas encore modifier.")
        _, debut, longueur = places[numero][0]
        neuf = b""
        if genre == b"Exif":   # 4 octets : où commence le vrai Exif
            debut, longueur = debut + 4 + entier(debut, 4), longueur - 4 - entier(debut, 4)
            neuf = exif or b"MM\0*\0\0\0\x08\0\0\0\0\0\0"   # un Exif vide, mais valable
            if len(neuf) > longueur:
                raise conversion.ErreurConversion("Les infos à garder ne tiennent plus dans cette photo : retirez-les toutes.")
        octets[debut:debut + longueur] = neuf.ljust(longueur, b"\0" if genre == b"Exif" else b" ")
    return bytes(octets)
