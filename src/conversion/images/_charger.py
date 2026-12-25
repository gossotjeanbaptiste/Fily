from PIL import Image, ImageOps

import conversion
from conversion import images


def _charger(source):
    """(image décodée et redressée, est-elle animée) ; un fichier illisible ou démesuré donne un message clair."""
    try:
        im = images._ouvrir(source)
        im.load()
    except Image.DecompressionBombError as e:
        raise conversion.ErreurConversion("Image trop grande : 300 millions de pixels au plus.") from e
    except Exception as e:
        raise conversion.ErreurConversion("Image illisible ou endommagée.") from e
    # MPO : photo de téléphone, suivie d'images de service (relief, HDR) ; ce n'est pas une animation
    animee = getattr(im, "n_frames", 1) > 1 and im.format != "MPO"
    if not animee:   # un téléphone enregistre la photo couchée, avec une note qui dit comment la tourner
        try:
            ImageOps.exif_transpose(im, in_place=True)
        except Exception:   # note abîmée : la photo se convertit quand même, telle quelle
            pass
    return im, animee
