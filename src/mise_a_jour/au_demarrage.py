import datetime
import logging
import threading

import mise_a_jour


def au_demarrage():
    """Appelé avant d'ouvrir l'interface : renvoie True si Fily doit se fermer pour installer une version déjà
    téléchargée. Sinon Fily s'ouvre tout de suite et la recherche se fait en arrière-plan (chercher)."""
    if not mise_a_jour.INSTALLEE:
        return False
    try:
        prete = mise_a_jour.pret()
        essai = prete and f"{prete[0]} {datetime.date.today().isoformat()}"
        # déjà tentée aujourd'hui et toujours pas installée : ouvrir Fily, pas recommencer sans fin
        if prete and not (mise_a_jour.ESSAI.exists() and mise_a_jour.ESSAI.read_text(encoding="utf-8") == essai):
            mise_a_jour.ESSAI.parent.mkdir(parents=True, exist_ok=True)
            mise_a_jour.ESSAI.write_text(essai, encoding="utf-8")   # avant de lancer : sans cette note, pas d'installation
            mise_a_jour.lancer_detache(mise_a_jour.commande_installation(prete[1]))
            return True
    except Exception:
        logging.getLogger("fily").warning("Mise à jour", exc_info=True)
    threading.Thread(target=mise_a_jour.chercher, daemon=True).start()
    return False
