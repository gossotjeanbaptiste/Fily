def _passage_valide(recu, debut, fin):
    """Vrai si debut et fin (secondes) bornent un passage du fichier reçu, d'un dixième de seconde au moins."""
    nombres = type(debut) in (int, float) and type(fin) in (int, float)
    return nombres and 0 <= debut and debut + 0.1 <= fin + 1e-6 and fin <= recu["duree"] + 1   # faux aussi pour NaN
