import parametres


def _valide(cle, valeur):
    """Vrai si valeur a le type attendu (strict : True n'est pas un nombre de cœurs) et fait partie des choix permis."""
    if cle == "favoris":
        return parametres._favoris_valides(valeur)
    return type(valeur) is type(parametres.DEFAUT[cle]) and valeur in parametres.CHOIX.get(cle, (valeur,))
