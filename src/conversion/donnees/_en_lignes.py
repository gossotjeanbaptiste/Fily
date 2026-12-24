from conversion import donnees


def _en_lignes(rangees):
    """Rangées d'un tableur (tuples de valeurs) -> lignes ; la première rangée donne les noms de colonnes, les rangées
    vides sont sautées. Une colonne sans nom s'appelle colonne_N, même si elle dépasse la première rangée."""
    premiere, *rangees = list(rangees) or [()]
    manquants = max(map(len, rangees), default=0) - len(premiere)
    entete = donnees._noms_uniques([str(h) if h is not None else f"colonne_{i + 1}"
                                    for i, h in enumerate([*premiere, *[None] * manquants])])
    return [dict(zip(entete, r)) for r in rangees if any(v is not None for v in r)]
