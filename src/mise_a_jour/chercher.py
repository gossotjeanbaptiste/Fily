import logging
import shutil

import mise_a_jour


def chercher():
    """Pendant que Fily tourne : télécharge la nouvelle version s'il y en a une, et la note prête (PRETE) :
    la page propose de redémarrer, sinon elle s'installe au prochain lancement.
    Une erreur (pas de connexion, GitHub injoignable, empreinte fausse) ne dérange pas Fily."""
    try:
        info = mise_a_jour.derniere_version(mise_a_jour.DEPOT)
        if not info:
            return
        if not mise_a_jour.plus_recente(info["version"]):   # à jour : le .msi déjà installé ne sert plus
            shutil.rmtree(mise_a_jour.NOTE.parent, ignore_errors=True)
            mise_a_jour.PRETE["version"] = None
            return
        if (mise_a_jour.pret() or [None])[0] != info["version"]:
            mise_a_jour.PRETE["version"] = None   # l'ancienne est effacée pendant ce téléchargement
            mise_a_jour.preparer(info)
        mise_a_jour.PRETE["version"] = None if mise_a_jour._deja_tentee(info["version"]) else info["version"]
    except Exception as e:
        logging.getLogger("fily").warning("Mise à jour : %s", e)
