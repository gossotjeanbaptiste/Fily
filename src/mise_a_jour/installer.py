import datetime

import mise_a_jour


def installer():
    """Lance l'installation de la version déjà téléchargée, qui attend la fermeture de Fily puis le relance.
    False s'il n'y en a pas, ou si elle a déjà été tentée aujourd'hui."""
    prete = mise_a_jour.pret()
    if not prete or mise_a_jour._deja_tentee(prete[0]):
        return False
    mise_a_jour.ESSAI.parent.mkdir(parents=True, exist_ok=True)
    # avant de lancer : sans cette note, pas d'installation
    mise_a_jour.ESSAI.write_text(f"{prete[0]} {datetime.date.today().isoformat()}", encoding="utf-8")
    mise_a_jour.lancer_detache(mise_a_jour.commande_installation(prete[1]))
    return True
