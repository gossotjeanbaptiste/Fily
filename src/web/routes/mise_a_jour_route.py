from flask import jsonify, request

import mise_a_jour
import web
from web import routes


def mise_a_jour_route():
    """GET : version prête à installer (None sinon), et ce qu'un redémarrage couperait ou effacerait.
    POST : l'installe. Fily se ferme, l'installeur le relance."""
    taches = list(web.TACHES.values())
    travaux = any(t["status"] == "working" and not t.get("abandon") for t in taches)
    if request.method == "POST":
        if travaux:
            return jsonify(error="Un travail est encore en cours : Fily ne redémarre pas."), 409
        if not mise_a_jour.installer():
            return jsonify(error="La mise à jour n'a pas pu être lancée. Quittez Fily, puis relancez-le."), 409
        return routes.quitter()
    # une lecture ou une écoute ne crée pas de fichier (voir taches)
    a_garder = any(t["status"] == "done" and not t.get("enregistre") and t.get("page") not in ("lecture", "ecoute") for t in taches)
    return jsonify(version=mise_a_jour.PRETE["version"], travaux=travaux, a_enregistrer=a_garder)
