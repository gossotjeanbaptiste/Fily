def _noms_uniques(noms):
    """Noms de colonnes sans doublon : deux colonnes « Nom » deviennent « Nom » et « Nom (2) » (sinon la seconde
    écraserait la première dans chaque ligne)."""
    vus = []
    for nom in noms:
        unique, n = nom, 1
        while unique in vus:
            n += 1
            unique = f"{nom} ({n})"
        vus.append(unique)
    return vus
