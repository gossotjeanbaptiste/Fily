import json

import parametres


def lire_parametres():
    """Paramètres enregistrés, complétés par les valeurs par défaut. Fichier absent ou abîmé, ou valeur du mauvais
    type (modifiée à la main) : valeur par défaut, pour que Fily démarre toujours."""
    try:
        lus = json.loads(parametres.FICHIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lus = {}
    lus = lus if isinstance(lus, dict) else {}
    return {cle: lus[cle] if type(lus.get(cle)) is type(defaut) else defaut for cle, defaut in parametres.DEFAUT.items()}
