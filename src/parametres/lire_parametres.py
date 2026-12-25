import json

import parametres


def lire_parametres():
    """Paramètres enregistrés, complétés par les valeurs par défaut. Fichier absent ou abîmé, ou valeur
    invalide (modifiée à la main) : valeur par défaut, pour que Fily démarre toujours."""
    try:
        with parametres.VERROU:
            texte = parametres.FICHIER.read_text(encoding="utf-8")
        lus = json.loads(texte)
    except (OSError, ValueError):
        lus = {}
    lus = lus if isinstance(lus, dict) else {}
    return {cle: lus[cle] if parametres._valide(cle, lus.get(cle)) else defaut for cle, defaut in parametres.DEFAUT.items()}
