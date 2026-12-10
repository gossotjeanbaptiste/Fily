import detection


def detecter(debut, fin, nom):
    """Vraie extension d'un fichier d'après son début et sa fin (octets), son nom ne servant qu'à départager du texte.
    Renvoie par exemple « png », « xlsx », « md », « zip », ou None si le contenu est inconnu."""
    return detection._binaire(debut, fin) or detection._texte(debut, nom, tronque=len(debut) >= detection.TAILLE)
