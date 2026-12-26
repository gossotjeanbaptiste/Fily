import base64
import binascii
import io

from PIL import Image

import conversion

COTE = 1400   # pixels, le plus grand côté qu'envoie la page


def lire_signature(adresse):
    """L'image (RGBA) d'une signature envoyée par la page : une adresse « data: » qui contient un PNG."""
    debut = "data:image/png;base64,"
    try:
        if not isinstance(adresse, str) or not adresse.startswith(debut):
            raise ValueError
        im = Image.open(io.BytesIO(base64.b64decode(adresse[len(debut):], validate=True)), formats=["PNG"])
        if max(im.size) > COTE:   # vu avant de décoder les pixels
            raise ValueError
        return im.convert("RGBA")
    except (ValueError, binascii.Error, OSError, SyntaxError, Image.DecompressionBombError) as e:
        raise conversion.ErreurConversion("Signature illisible : dessinez-la à nouveau.") from e
