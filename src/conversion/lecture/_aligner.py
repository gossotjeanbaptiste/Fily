import difflib


def _aligner(rangees, texte):
    """Place chaque ligne du texte corrigé là où la page l'avait : [(x, y, largeur, hauteur, texte)]. Une ligne corrigée
    prend la place de celle qu'elle remplace, une ligne ajoutée celle d'au-dessus."""
    avant = ["  ".join(b[4] for b in rangee) for rangee in rangees]
    apres = [ligne.rstrip() for ligne in texte.replace("\r\n", "\n").split("\n")]

    def place(rang):
        for rangee in [*reversed(rangees[:rang + 1]), *rangees[rang + 1:]]:   # au-dessus, sinon en dessous
            if rangee:
                x, y = min(b[0] for b in rangee), min(b[1] for b in rangee)
                return x, y, max(b[0] + b[2] for b in rangee) - x, max(b[1] + b[3] for b in rangee) - y
        return 0.05, 0.05, 0.9, 0.02   # page où rien n'avait été lu

    blocs = []
    for genre, a1, a2, b1, b2 in difflib.SequenceMatcher(None, avant, apres, autojunk=False).get_opcodes():
        if genre == "equal":
            blocs += [bloc for rangee in rangees[a1:a2] for bloc in rangee]
        elif genre != "delete":
            blocs += [(*place(min(a1 + i, max(a1, a2 - 1))), ligne) for i, ligne in enumerate(apres[b1:b2]) if ligne]
    return blocs
