import re

from flask import jsonify, request

import web
from web import routes


def texte_lire():
    """Lance la lecture : {id, langue}. id : fichier reçu par /api/pdf/ajouter. Son résultat se lit par /api/texte/lu."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    jid, langue = d.get("id"), d.get("langue")
    recu = web.TACHES.get(jid) if isinstance(jid, str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "pdf":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    if not isinstance(langue, str) or not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*", langue):   # part dans une commande
        return jsonify(error="Langue inconnue."), 400
    return routes._lancer_tache(recu, "lecture", "lecture.json", "json", langue=langue)
