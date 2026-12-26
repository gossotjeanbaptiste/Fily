from flask import abort, send_file

import web


def retoucher_vue(jid):
    """L'image reçue, réduite, pour la page : le navigateur ne sait pas lire tous les formats."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "recu" or t["page"] != "retoucher":
        abort(404)
    return send_file(t["out"].with_name("vue.png"), mimetype="image/png")
