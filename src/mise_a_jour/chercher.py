import logging
import shutil

import mise_a_jour


def chercher():
    """Pendant que Fily tourne : télécharge la nouvelle version s'il y en a une, pour l'installer au prochain lancement.
    Une erreur (pas de connexion, GitHub injoignable, empreinte fausse) ne dérange pas Fily."""
    try:
        info = mise_a_jour.derniere_version(mise_a_jour.DEPOT)
        if not info:
            return
        if not mise_a_jour.plus_recente(info["version"]):   # à jour : le .msi déjà installé ne sert plus
            shutil.rmtree(mise_a_jour.NOTE.parent, ignore_errors=True)
        elif (mise_a_jour.pret() or [None])[0] != info["version"]:
            mise_a_jour.preparer(info)
    except Exception as e:
        logging.getLogger("fily").warning("Mise à jour : %s", e)
