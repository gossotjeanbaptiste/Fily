import detection


def detecter(debut, fin, nom, taille=None):
    """Vraie extension d'un fichier d'après son début et sa fin (octets), son nom ne servant qu'à départager du texte,
    et sa taille (si connue) à reconnaître un STL binaire.
    Renvoie par exemple « png », « xlsx », « md », « zip », ou None si le contenu est inconnu."""
    return detection._stl_binaire(debut, taille) or detection._binaire(debut, fin) or detection._texte(debut, nom, tronque=len(debut) >= detection.TAILLE)
