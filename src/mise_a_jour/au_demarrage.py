import datetime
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
        essai = f"{info['version']} {datetime.date.today().isoformat()}"
        if mise_a_jour.ESSAI.exists() and mise_a_jour.ESSAI.read_text(encoding="utf-8") == essai:
            return False   # déjà tentée aujourd'hui et toujours pas installée : ouvrir Fily, pas recommencer sans fin
        msi = mise_a_jour.preparer(info)
        mise_a_jour.ESSAI.parent.mkdir(parents=True, exist_ok=True)
        mise_a_jour.ESSAI.write_text(essai, encoding="utf-8")   # avant de lancer : sans cette note, pas d'installation
        mise_a_jour.lancer_detache(mise_a_jour.commande_installation(msi))
    except Exception:
        return False
    return True
