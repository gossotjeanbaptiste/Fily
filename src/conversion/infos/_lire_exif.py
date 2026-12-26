import langue
from conversion import infos


def _lire_exif(exif):
    """Infos d'un Exif de Pillow : {sorte: [valeurs]}."""
    trouve = {}
    details, gps = exif.get_ifd(infos.DETAILS), exif.get_ifd(infos.GPS)
    for sorte, champs in infos.CHAMPS.items():
        for champ in champs - infos.SANS_INTERET:
            texte = infos._propre(exif.get(champ) or details.get(champ) or "")
            if texte and not texte.startswith("0000:00:00"):   # date jamais réglée
                trouve.setdefault(sorte, []).append(texte)
    if "appareil" in trouve:   # marque, modèle, puis le reste (objectif, numéros de série)
        ordre = [infos._propre(exif.get(c) or "") for c in (0x010F, 0x0110)]
        trouve["appareil"].sort(key=lambda t: ordre.index(t) if t in ordre else 2)
    if infos.FABRICANT in details:   # données propres à la marque, souvent avec un numéro de série
        trouve.setdefault("appareil", []).append(langue.message("données du fabricant"))
    if gps:
        def degres(champ, signe, negatif):
            d, m, s = (float(x) for x in gps[champ])
            return (d + m / 60 + s / 3600) * (-1 if infos._propre(gps.get(signe, "")).upper().startswith(negatif) else 1)
        try:
            trouve["lieu"] = [f"{degres(2, 1, 'S'):.5f}, {degres(4, 3, 'W'):.5f}"]
        except (KeyError, TypeError, ValueError, ZeroDivisionError):   # altitude ou heure seules, ou coordonnées abîmées
            trouve["lieu"] = [langue.message("données GPS sans position lisible")]
    return trouve
