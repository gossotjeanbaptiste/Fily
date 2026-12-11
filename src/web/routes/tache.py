from flask import abort, jsonify

import web


def tache(jid):
    t = web.TACHES.get(jid) or abort(404)
    return jsonify({k: v for k, v in t.items() if k not in ("out", "reglages", "abandon")})   # chemins internes
