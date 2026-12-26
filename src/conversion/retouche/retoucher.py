import conversion
from conversion import images, retouche


def retoucher(source, dossier, progression, cible, **reglages):
    """Copie retouchée de l'image, dans le format cible. Renvoie le chemin produit."""
    progression(None)
    im, _ = images._charger(source)
    profil, date = images._profil_et_date(im)
    im = retouche._appliquer(images._adapter(im, "png").convert("RGBA"), **reglages)
    if im.getchannel("A").getextrema()[0] == 255:
        im = im.convert("RGB")
    octets = images._encoder(im, cible, retouche.SORTIES[cible], profil, date)
    if octets is None:
        raise conversion.ErreurConversion(f"Image trop grande pour le {cible.upper()}. Choisissez PNG, ou une largeur plus petite.")
    sortie = dossier / f"resultat.{cible}"
    sortie.write_bytes(octets)
    return sortie
