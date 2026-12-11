import json

import parametres


def ecrire_parametres(changements):
    """Enregistre les paramètres connus de changements (les autres clés sont ignorées) ; renvoie l'ensemble."""
    valeurs = parametres.lire_parametres()
    for cle, defaut in parametres.DEFAUT.items():
        if cle in changements:
            if type(changements[cle]) is not type(defaut):   # strict : True n'est pas un nombre de cœurs
                raise ValueError(f"Paramètre {cle} invalide.")
            valeurs[cle] = changements[cle]
    parametres.FICHIER.parent.mkdir(parents=True, exist_ok=True)
    parametres.FICHIER.write_text(json.dumps(valeurs, indent=1), encoding="utf-8")
    return valeurs
