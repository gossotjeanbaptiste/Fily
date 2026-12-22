import json

import parametres


def ecrire_parametres(changements):
    """Enregistre les paramètres connus de changements (les autres clés sont ignorées) ; renvoie l'ensemble."""
    valeurs = parametres.lire_parametres()
    for cle in parametres.DEFAUT:
        if cle in changements:
            if not parametres._valide(cle, changements[cle]):
                raise ValueError(f"Paramètre {cle} invalide.")
            valeurs[cle] = changements[cle]
    parametres.FICHIER.parent.mkdir(parents=True, exist_ok=True)
    parametres.FICHIER.write_text(json.dumps(valeurs, indent=1), encoding="utf-8")
    return valeurs
