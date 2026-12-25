from pathlib import Path

from flask import jsonify, request

import web
from web import routes


def couper_lancer():
    """Lance la coupe : {id, debut, fin, precis}. id : fichier reçu par /api/couper/ajouter ; debut et fin en secondes."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    jid, debut, fin, precis = d.get("id"), d.get("debut"), d.get("fin"), d.get("precis", True)
    recu = web.TACHES.get(jid) if isinstance(jid, str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "couper":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    if type(debut) not in (int, float) or type(fin) not in (int, float) or type(precis) is not bool:
        return jsonify(error="Demande illisible."), 400
    if not (0 <= debut and debut + 0.1 <= fin + 1e-6 and fin <= recu["duree"] + 1):   # faux aussi pour NaN
        return jsonify(error="Passage impossible : la fin doit venir après le début, dans la durée du fichier."), 400
    ext = recu["out"].suffix[1:]
    return routes._lancer_tache(recu, "couper", f"{Path(recu['name']).stem}-coupe.{ext}", ext, debut=debut, fin=fin, precis=precis)
