import json

from flask import abort, jsonify

import web


def texte_lu(jid):
    """Texte de chaque page lue ; deja : la page avait déjà le sien."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done" or t["page"] != "lecture":
        abort(404)
    return jsonify([{"texte": p["texte"], "deja": p["rangees"] is None} for p in json.loads(t["out"].read_text(encoding="utf-8"))])
