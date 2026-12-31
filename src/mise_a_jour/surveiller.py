import time

import mise_a_jour


def surveiller():
    """Cherche une nouvelle version au lancement, puis toutes les 6 heures : Fily peut tourner des jours près de l'horloge."""
    while True:
        mise_a_jour.chercher()
        time.sleep(mise_a_jour.TOUTES_LES)
