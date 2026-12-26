import conversion
import formats
from conversion import filigrane, images


def _sur_image(source, sortie, **reglages):
    """Copie de l'image avec le filigrane, dans son format si Fily sait l'écrire, sinon en JPG (PNG si elle a de la
    transparence). sortie : chemin sans extension ; renvoie le chemin écrit."""
    im, _ = images._charger(source)
    profil, date = images._profil_et_date(im)
    im = images._adapter(im, "png").convert("RGBA")
    transparente = im.getchannel("A").getextrema()[0] < 255
    filigrane._poser(im, **reglages)
    ext = formats.extension(source.name)
    cible = formats.SYNONYMES.get(ext, ext)
    if cible not in filigrane.SORTIES:
        cible = "png" if transparente else "jpg"
    octets = images._encoder(im if transparente else im.convert("RGB"), cible, filigrane.SORTIES[cible], profil, date)
    if octets is None:
        raise conversion.ErreurConversion(f"Image trop grande pour le {cible.upper()}. Convertissez-la d'abord en PNG.")
    sortie = sortie.with_name(f"{sortie.name}.{cible}")
    sortie.write_bytes(octets)
    return sortie
