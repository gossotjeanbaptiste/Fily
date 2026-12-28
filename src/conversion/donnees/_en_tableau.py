import conversion


def _en_tableau(data):
    """Lignes d'un contenu structuré (JSON, YAML, TOML, XML) : une liste d'objets, un objet seul, ou {"clé": [ ... ]} ;
    et les champs à côté de cette liste, qui n'y ont pas leur place."""
    laisses = []
    if isinstance(data, dict):
        listes = [v for v in data.values() if isinstance(v, list)]
        # une liste vide ou de simples valeurs n'est pas le tableau : l'objet entier fait une ligne
        if len(listes) == 1 and listes[0] and all(isinstance(r, dict) for r in listes[0]):
            laisses, data = [str(k) for k, v in data.items() if v is not listes[0]], listes[0]
        else:
            data = [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise conversion.ErreurConversion("Ce fichier doit contenir une liste d'objets pour devenir un tableau.")
    return data, laisses
