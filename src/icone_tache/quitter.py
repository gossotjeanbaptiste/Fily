import icone_tache


def quitter():
    """Ferme Fily (serveur compris) en retirant d'abord l'icône."""
    icone_tache.arreter()
    icone_tache.atexit._run_exitfuncs()   # os._exit les saute : dossier de travail effacé, comme à une fermeture normale
    icone_tache.os._exit(0)
