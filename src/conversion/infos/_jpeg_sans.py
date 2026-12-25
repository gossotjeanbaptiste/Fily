import re

import conversion


def _jpeg_sans(octets, exif):
    """(JPEG avec cet Exif et rien d'autre que l'image, octets rangés après elle). Gardés : JFIF, profil de couleurs et
    marque d'Adobe, sans lesquels les couleurs changeraient. Après la fin de l'image se cachent une vidéo (photo animée)
    ou une seconde image (HDR), avec leurs propres infos : elles ne suivent pas."""
    if exif and len(exif) > 65_000:
        raise conversion.ErreurConversion("Les infos à garder sont trop longues pour une photo JPG : retirez aussi le titre et les commentaires.")
    app1 = b"\xff\xe1" + (len(exif) + 8).to_bytes(2, "big") + b"Exif\0\0" + exif if exif else b""
    morceaux, place, pos = [b"\xff\xd8"], 1, 2
    while pos + 4 <= len(octets):
        if octets[pos] != 0xFF:
            raise conversion.ErreurConversion("Cette photo est abîmée : Fily ne peut pas en faire une copie sûre.")
        marque = octets[pos + 1]
        if marque == 0xFF:   # remplissage
            pos += 1
            continue
        if marque == 0xD9:
            break
        fin = pos + 2 + int.from_bytes(octets[pos + 2:pos + 4], "big")
        segment = octets[pos:fin]
        pos = fin
        if marque == 0xE0 and segment[4:9] == b"JFIF\0":
            place = len(morceaux) + 1   # l'Exif vient juste après
        elif (0xE0 <= marque <= 0xEF and not (marque == 0xE2 and segment[4:16] == b"ICC_PROFILE\0") and marque != 0xEE) or marque == 0xFE:
            continue
        morceaux.append(segment)
        if marque == 0xDA:   # l'image elle-même, jusqu'à la prochaine marque
            suite = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]").search(octets, pos)
            fin = suite.start() if suite else len(octets)
            morceaux.append(octets[pos:fin])
            pos = fin
    morceaux.insert(place, app1)
    return b"".join([*morceaux, b"\xff\xd9"]), max(0, len(octets) - pos - 2)
