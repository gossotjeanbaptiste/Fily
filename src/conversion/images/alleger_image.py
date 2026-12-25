import functools
import io

from PIL import Image

import conversion
import formats
from conversion import images

PREFERES = ["jpg", "webp", "avif", "png", "pdf"]   # à qualité égale : le mieux accepté d'abord, le PDF en dernier recours


def alleger_image(source, dossier, progression, poids, acceptes, cote=None, reduire=True):
    """Page Alléger : (fichier, bilan) de l'image la moins abîmée qui respecte ce qu'un site demande : au plus poids
    octets, un des formats acceptes, et un plus grand côté de cote pixels. Une image déjà conforme est rendue telle quelle.
    reduire : droit de baisser les dimensions quand la qualité deviendrait trop basse."""
    im, animee = images._charger(source)
    ext = formats.SYNONYMES.get(formats.extension(source.name), formats.extension(source.name))
    bilan = {"format": ext, "format_avant": ext, "avant": im.size, "apres": im.size, "qualite": None, "intacte": True, "blanc": False}
    if ext in acceptes and source.stat().st_size <= poids and max(im.size) <= (cote or max(im.size)):
        images._poser_apercus(dossier, im, im)
        return source, bilan
    if animee:
        raise conversion.ErreurConversion("Seule une image fixe peut être allégée.")
    profil, date = images._profil_et_date(im)
    im = images._adapter(im, "png").convert("RGBA")
    transparente = im.getchannel("A").getextrema()[0] < 255
    im = origine = im if transparente else im.convert("RGB")
    if cote and max(im.size) > cote:
        im = im.resize([max(1, c * cote // max(im.size)) for c in im.size], Image.Resampling.LANCZOS)

    def encoder(cible, qualite, vue=im):
        progression(None)   # la croix arrête entre deux essais
        return images._encoder(vue, cible, qualite, profil, date)

    echantillon = images._echantillon(im)
    surface = im.size[0] * im.size[1] / (echantillon.size[0] * echantillon.size[1])

    @functools.lru_cache(maxsize=None)
    def estimer(cible, qualite):
        return len(encoder(cible, qualite, echantillon) or b"") * surface or float("inf")   # trop grande pour ce format

    choix = sorted(acceptes, key=lambda f: (f != ext, PREFERES.index(f)))   # le format d'origine d'abord
    garde_transparence = [f for f in choix if f in ("webp", "avif", "png")] if transparente else choix
    trouve = None
    for groupe in filter(None, (garde_transparence, [f for f in choix if f not in garde_transparence])):   # fond blanc : en dernier
        trouve = images._meilleure_qualite(encoder, estimer, groupe, poids) or reduire and images._plus_petite(im, encoder, estimer, groupe, poids)
        if trouve:
            break
    if not trouve:
        limite = f"{poids / 1e6:.3g} Mo".replace(".", ",") if poids >= 1e6 else f"{poids / 1e3:.3g} Ko".replace(".", ",")
        conseil = "Augmentez le poids maximum." if reduire else "Autorisez la réduction des dimensions, ou acceptez un format plus léger."
        raise conversion.ErreurConversion(f"Impossible de descendre sous {limite} sans trop abîmer l'image. {conseil}")
    cible, qualite, octets = trouve
    sortie = dossier / f"{source.stem}-allegee.{cible}"
    sortie.write_bytes(octets)
    if cible == "pdf":   # un PDF contient ce même JPEG : c'est lui qu'on relit pour l'aperçu et les dimensions
        import pypdfium2
        with pypdfium2.PdfDocument(octets) as pdf:
            taille = [round(c) for c in pdf[0].get_size()]   # 72 points par pouce : un point vaut un pixel
            apres = pdf[0].render(scale=min(1, 1600 / max(taille))).to_pil()
    else:
        apres = Image.open(io.BytesIO(octets))
        taille = apres.size
    images._poser_apercus(dossier, origine, apres)
    bilan.update(format=cible, apres=list(taille), qualite=qualite, intacte=False, blanc=transparente and cible in ("jpg", "pdf"))
    return sortie, bilan
