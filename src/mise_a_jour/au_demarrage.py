import logging
import threading

import mise_a_jour


def au_demarrage():
    """Appelé avant d'ouvrir l'interface : renvoie True si Fily doit se fermer pour installer une version déjà
    téléchargée. Sinon Fily s'ouvre tout de suite et la recherche se fait en arrière-plan (surveiller)."""
    if not mise_a_jour.INSTALLEE:
        return False
    try:
        if mise_a_jour.installer():
            return True
    except Exception:
        logging.getLogger("fily").warning("Mise à jour", exc_info=True)
    threading.Thread(target=mise_a_jour.surveiller, daemon=True).start()
    return False
