import os
import threading

import conversion
import mise_a_jour

VERROU = threading.Lock()   # deux images en même temps : un seul téléchargement


def _recuperer_modele(chemin, url, empreinte, echec, progression):
    """Un modèle rangé dans %LOCALAPPDATA%\\Fily, récupéré la première fois qu'il sert : l'installeur reste léger.
    progression(f) suit le téléchargement ; son arrêt (fichier retiré de la liste) l'interrompt."""
    if chemin.exists():
        return chemin
    while not VERROU.acquire(timeout=0.5):
        progression(0)   # la croix arrête aussi pendant l'attente
    tmp = chemin.with_suffix(".tmp")
    try:
        if chemin.exists():   # récupéré par l'autre pendant l'attente
            return chemin
        chemin.parent.mkdir(parents=True, exist_ok=True)
        mise_a_jour._telecharger(url, tmp, timeout=30, progression=progression)
        if mise_a_jour.empreinte(tmp) != empreinte:
            raise ValueError("empreinte SHA-256 différente : fichier corrompu ou modifié")
        os.replace(tmp, chemin)   # jamais de modèle à moitié écrit
        return chemin
    except conversion.ErreurConversion:   # retiré de la liste
        raise
    except Exception as e:
        raise conversion.ErreurConversion(f"{echec} Vérifiez votre connexion à Internet, puis réessayez.") from e
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:   # encore tenu par l'antivirus : écrasé au prochain essai
            pass
        VERROU.release()
