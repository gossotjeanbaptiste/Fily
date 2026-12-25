from flask import abort, send_file

import web


def sous_titres_lus(jid):
    """Lignes entendues : {langue, lignes: [{debut, fin, texte}]}."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done" or t["page"] != "ecoute":
        abort(404)
    return send_file(t["out"].resolve(), mimetype="application/json")
