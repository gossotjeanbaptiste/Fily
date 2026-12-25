from conversion import allegement


def _premier_niveau(fabriquer, poids, reduire, progression):
    """Le document le moins abîmé qui tient dans poids : fabriquer(cote, qualite) rend (octets, images refaites). D'abord sans
    toucher aux images, puis par dichotomie, au quart de niveau près. None si même le dernier est trop lourd."""
    progression(None)
    resultat = fabriquer(None, None)
    if len(resultat[0]) <= poids:
        return resultat
    bas, haut, trouve = 0, 4 * (len(allegement.NIVEAUX) - 1), None
    while bas <= haut:
        progression(None)   # la croix arrête entre deux essais
        milieu = (bas + haut) // 2
        rang, quart = divmod(milieu, 4)
        suivant = allegement.NIVEAUX[min(rang + 1, len(allegement.NIVEAUX) - 1)]
        cote, qualite = (a + (b - a) * quart // 4 for a, b in zip(allegement.NIVEAUX[rang], suivant))
        resultat = fabriquer(cote if reduire else None, qualite)
        if len(resultat[0]) <= poids:
            trouve, haut = resultat, milieu - 1
        else:
            bas = milieu + 1
    return trouve
