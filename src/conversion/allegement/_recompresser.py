import io

from PIL import Image


def _recompresser(im, cote, qualite, sorte="JPEG"):
    """Octets de l'image, au plus cote pixels (None : dimensions gardées) ; un PNG passe à 256 couleurs quand la qualité baisse,
    tramées pour qu'un dégradé ne devienne pas des bandes ; sa transparence reste exacte, sauf tout en bas."""
    options = {k: im.info[k] for k in ("icc_profile", "exif") if im.info.get(k)}
    if cote and max(im.size) > cote:
        im = im.convert("RGBA" if im.mode in ("P", "PA") and sorte == "PNG" else im.mode if im.mode != "P" else "RGB")
        im = im.resize([max(1, c * cote // max(im.size)) for c in im.size], Image.Resampling.LANCZOS)
    tampon = io.BytesIO()
    if sorte == "PNG":
        if qualite < 50 and im.mode == "RGBA":   # dernier recours, trois fois plus léger : des bandes plutôt qu'un refus
            im = im.quantize(256, Image.Quantize.FASTOCTREE)
        elif qualite < 70 and im.mode in ("RGB", "RGBA"):
            couleurs = im.convert("RGB")
            couleurs = couleurs.quantize(palette=couleurs.quantize(256, Image.Quantize.MEDIANCUT), dither=Image.Dither.FLOYDSTEINBERG)
            if im.mode == "RGBA":
                couleurs = couleurs.convert("RGB")
                couleurs.putalpha(im.getchannel("A"))
            im = couleurs
        im.save(tampon, "PNG", optimize=True, **options)
    else:
        im.save(tampon, "JPEG", quality=qualite, optimize=True, **options)
    return tampon.getvalue()
