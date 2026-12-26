import re

import langue


def _anglais(nom, texte):
    """Ce texte en anglais d'après un catalogue, ou tel quel. Les variables d'une phrase (une raison, un poids…) sont traduites aussi."""
    if (exact := langue._catalogue(nom).get(texte)) is not None:
        return exact
    if m := re.fullmatch(r"(\d+)(?:,(\d+))? ([KMG])?o", texte):
        return f"{m[1]}{'.' + m[2] if m[2] else ''} {m[3] or ''}B"
    for motif, en in langue._gabarits(nom):
        if m := motif.fullmatch(texte):
            return re.sub(r"\{(\d)\}", lambda v: langue._anglais(nom, m[f"v{v[1]}"]), en)
    return texte
