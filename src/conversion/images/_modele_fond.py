import os

import conversion
import mise_a_jour
from conversion import images


def _modele_fond(progression):
    """Le modèle IS-Net rangé dans %LOCALAPPDATA%\\Fily, récupéré à la première image détourée : l'installeur pèse
    178 Mo de moins. progression(f) suit le téléchargement ; son arrêt (fichier retiré de la liste) l'interrompt."""
    modele = images.MODELE_FOND
    if modele.exists():
        return modele
    tmp = modele.with_suffix(".tmp")
    try:
        modele.parent.mkdir(parents=True, exist_ok=True)
        mise_a_jour._telecharger(images.MODELE_FOND_URL, tmp, timeout=30, progression=progression)
        if mise_a_jour.empreinte(tmp) != images.MODELE_FOND_SHA256:
            raise ValueError("empreinte SHA-256 différente : fichier corrompu ou modifié")
        os.replace(tmp, modele)   # jamais de modèle à moitié écrit
        return modele
    except conversion.ErreurConversion:   # retiré de la liste
        raise
    except Exception as e:
        raise conversion.ErreurConversion("Le modèle qui enlève le fond (178 Mo, une seule fois) n'a pas pu être récupéré. "
                                          "Vérifiez votre connexion à Internet, puis réessayez.") from e
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:   # encore tenu par l'antivirus : écrasé au prochain essai
            pass
