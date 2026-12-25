from PIL import Image

from conversion import infos


def _nouvel_exif(exif, ailleurs, garder):
    """Exif réduit aux sortes gardées, avec toujours le sens de la photo ; None s'il ne reste rien. Reconstruit champ par
    champ : une info inconnue de Fily, la vignette (parfois la photo d'avant un recadrage) et les données du fabricant
    ne suivent pas."""
    neuf = Image.Exif()
    voulus = set().union(*(infos.CHAMPS[s] for s in garder if s in infos.CHAMPS))
    connus = set().union(*infos.CHAMPS.values()) | {infos.FABRICANT, 0xA005}

    def valeur(v):   # texte lu en latin-1 par Pillow, qui n'écrirait que de l'ASCII
        return v.encode("latin-1", "replace") if isinstance(v, str) else v

    for champ, v in exif.items():
        if champ in voulus:
            neuf[champ] = valeur(v)
    if exif.get(infos.ORIENTATION, 1) != 1:
        neuf[infos.ORIENTATION] = exif[infos.ORIENTATION]
    details = {c: valeur(v) for c, v in exif.get_ifd(infos.DETAILS).items()
               if c in voulus or ("appareil" in garder and c not in connus)}   # réglages de prise de vue : avec l'appareil
    if details:
        neuf[infos.DETAILS] = details
    if "lieu" in garder and exif.get_ifd(infos.GPS):
        neuf[infos.GPS] = {c: valeur(v) for c, v in exif.get_ifd(infos.GPS).items()}
    for sorte in set(garder) & infos.RECOPIE.keys() & ailleurs.keys():
        if not any(c in neuf for c in infos.CHAMPS[sorte]):
            neuf[infos.RECOPIE[sorte]] = ailleurs[sorte][0].encode()
    if not len(neuf):
        return None
    octets = neuf.tobytes()
    return octets.removeprefix(b"Exif\0\0")
