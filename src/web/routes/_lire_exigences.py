import json

from conversion import allegement


def _lire_exigences(texte):
    """Ce que le site demande (page Alléger), vérifié : arguments de allegement.alleger, ou None si c'est invalide."""
    try:
        e = json.loads(texte)
        poids, acceptes, cote, reduire = e["poids"], e["formats"], e.get("cote"), e.get("reduire", True)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return None
    entier = lambda v: type(v) is int and v > 0
    permis = set().union(*allegement.ACCEPTES.values())
    if not entier(poids) or not (cote is None or entier(cote)) or type(reduire) is not bool:
        return None
    if not isinstance(acceptes, list) or not acceptes or not all(isinstance(f, str) and f in permis for f in acceptes):
        return None
    return {"poids": poids, "acceptes": sorted(set(acceptes)), "cote": cote, "reduire": reduire}
