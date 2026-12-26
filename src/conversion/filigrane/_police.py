import os
from pathlib import Path

from PIL import ImageFont

import conversion
from conversion import filigrane


def _police(texte, taille):
    """Première police de Windows qui sait écrire tout le texte : une lettre inconnue donnerait un carré vide."""
    dossier, trouvee = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Fonts", False
    for nom in filigrane.POLICES:
        try:
            police = ImageFont.truetype(str(dossier / nom), taille)
        except OSError:
            continue
        trouvee, inconnu = True, bytes(police.getmask("\U0010ffff"))
        if all(c.isspace() or bytes(police.getmask(c)) != inconnu for c in set(texte)):
            return police
    if trouvee:
        raise conversion.ErreurConversion("Windows n'a pas de police pour écrire ce texte. Essayez d'autres caractères.")
    return ImageFont.load_default(taille)
