import math


def _favoris_valides(favoris):
    """Vrai si ce sont les réglages favoris de la page Alléger : [{nom, poids, unite, cote, formats, reduire}], 20 au plus,
    chacun avec son propre nom."""
    def bon(f):
        return (isinstance(f, dict) and f.keys() == {"nom", "poids", "unite", "cote", "formats", "reduire"}
                and isinstance(f["nom"], str) and f["nom"].strip() == f["nom"] and 0 < len(f["nom"]) <= 40
                and type(f["poids"]) in (int, float) and math.isfinite(f["poids"]) and f["poids"] > 0 and f["unite"] in ("Mo", "Ko")
                and (f["cote"] is None or type(f["cote"]) is int and f["cote"] > 0) and type(f["reduire"]) is bool
                and isinstance(f["formats"], list) and 0 < len(f["formats"]) <= 30 and all(isinstance(x, str) and len(x) <= 5 for x in f["formats"]))
    return isinstance(favoris, list) and len(favoris) <= 20 and all(map(bon, favoris)) and len({f["nom"].casefold() for f in favoris}) == len(favoris)
