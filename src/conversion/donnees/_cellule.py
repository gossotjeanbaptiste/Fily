import json


def _cellule(valeur):
    """Valeur écrivable dans une cellule : les objets et listes imbriqués deviennent du texte JSON."""
    return json.dumps(valeur, ensure_ascii=False) if isinstance(valeur, (dict, list)) else valeur
