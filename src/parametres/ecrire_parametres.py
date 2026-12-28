import json
import os

import langue
import parametres


def ecrire_parametres(changements):
    """Enregistre les paramètres connus de changements (les autres clés sont ignorées) ; renvoie l'ensemble."""
    with parametres.VERROU:
        valeurs = parametres.lire_parametres()
        for cle in parametres.DEFAUT:
            if cle in changements:
                if not parametres._valide(cle, changements[cle]):
                    raise ValueError(f"Paramètre {cle} invalide.")
                valeurs[cle] = changements[cle]
                if cle == "favoris" and langue.courante() == "en":   # la page anglaise renvoie traduits ceux fournis avec Fily : gardés en français
                    fournis = {langue.message(f["nom"]): f["nom"] for f in parametres.DEFAUT["favoris"]}
                    valeurs[cle] = [{**f, "nom": fournis.get(f["nom"], f["nom"])} for f in valeurs[cle]]
        parametres.FICHIER.parent.mkdir(parents=True, exist_ok=True)
        tmp = parametres.FICHIER.with_suffix(".tmp")
        tmp.write_text(json.dumps(valeurs, indent=1), encoding="utf-8")
        os.replace(tmp, parametres.FICHIER)   # PC coupé en pleine écriture : l'ancien fichier reste entier
        return valeurs
