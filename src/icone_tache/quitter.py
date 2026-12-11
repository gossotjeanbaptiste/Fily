import icone_tache


def quitter():
    """Ferme Fily (serveur compris) en retirant d'abord l'icône."""
    icone_tache.arreter()
    icone_tache.os._exit(0)
