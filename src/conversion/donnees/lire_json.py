import json

import conversion


def lire_json(source):
    """Lignes d'un JSON : une liste d'objets, un objet seul, ou {"clé": [ ... ]}."""
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        raise conversion.ErreurConversion("JSON invalide.") from e
    if isinstance(data, dict):
        listes = [v for v in data.values() if isinstance(v, list)]
        data = listes[0] if len(listes) == 1 else [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise conversion.ErreurConversion("Le JSON doit être une liste d'objets pour devenir un tableau.")
    return data
