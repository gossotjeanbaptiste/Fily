import langue
import parametres


def courante():
    """La langue de Fily, « fr » ou « en » : celle choisie dans les Paramètres, sinon celle de Windows."""
    return parametres.lire_parametres()["langue"] or langue._de_windows()
