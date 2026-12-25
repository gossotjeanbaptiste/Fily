def _en_rangees(lignes):
    """Lignes lues, telles qu'on les voit : [[(x, y, largeur, hauteur, texte)…]]. Le moteur lit par colonnes, et met les
    prix d'une facture après tous les libellés : un bout de ligne court retrouve celui qui est à sa gauche. Un long reste
    à part, c'est la colonne d'un journal. Une rangée vide sépare deux paragraphes."""
    blocs = []
    for mots in lignes:
        x, y = min(m[0] for m in mots), min(m[1] for m in mots)
        blocs.append((x, y, max(m[0] + m[2] for m in mots) - x, max(m[1] + m[3] for m in mots) - y, " ".join(m[4] for m in mots)))
    rangees = []
    for bloc in blocs:
        x, y, _, h, texte = bloc
        voisine = None
        if len(texte.split()) <= 3:
            for rangee in rangees:
                gauche = rangee[-1]
                commun = min(y + h, gauche[1] + gauche[3]) - max(y, gauche[1])
                if gauche[0] + gauche[2] <= x and commun > min(h, gauche[3]) / 2:
                    voisine = rangee
        voisine.append(bloc) if voisine else rangees.append([bloc])
    sortie = []
    for rangee in rangees:
        if sortie:
            _, y, _, h, _ = sortie[-1][0]
            if rangee[0][1] - (y + h) > 1.2 * h or rangee[0][1] < y:   # grand blanc, ou retour en haut : nouvelle colonne
                sortie.append([])
        sortie.append(rangee)
    return sortie
