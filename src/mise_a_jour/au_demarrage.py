import shutil

import mise_a_jour


def au_demarrage():
    """Appelé avant d'ouvrir l'interface : renvoie True si Fily doit se fermer pour installer une nouvelle version.
    Toute erreur (pas de connexion, GitHub injoignable, empreinte fausse) laisse simplement Fily démarrer."""
    if not mise_a_jour.INSTALLEE:
        return False
    try:
        info = mise_a_jour.derniere_version(mise_a_jour.DEPOT)
        if not info or not mise_a_jour.plus_recente(info["version"]):
            if info:   # à jour : le .msi d'une mise à jour passée ne sert plus
                shutil.rmtree(mise_a_jour.dossier_telechargement(), ignore_errors=True)
            return False
        msi = mise_a_jour.preparer(info)
    except Exception:
        return False
    mise_a_jour.lancer_detache(mise_a_jour.commande_installation(msi))
    return True
