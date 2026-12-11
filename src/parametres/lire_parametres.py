import json

import parametres


def lire_parametres():
    """Paramètres enregistrés, complétés par les valeurs par défaut (fichier absent ou abîmé : valeurs par défaut)."""
    try:
        lus = json.loads(parametres.FICHIER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        lus = {}
    return {cle: type(defaut)(lus.get(cle, defaut)) for cle, defaut in parametres.DEFAUT.items()}
