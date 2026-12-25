import io

from conversion import images


def _encoder(im, cible, qualite, profil, date):
    """Octets de l'image dans ce format, ou None si le format n'accepte pas une image aussi grande."""
    if max(im.size) > images.COTE_MAX.get(cible, max(im.size)):
        return None
    im, tampon = images._adapter(im, cible), io.BytesIO()
    options = {"quality": qualite} if qualite else {}
    im.save(tampon, images.FORMATS_PIL.get(cible, cible.upper()), **options, **images._couleurs_et_date(im, cible, profil, date))
    return tampon.getvalue()
