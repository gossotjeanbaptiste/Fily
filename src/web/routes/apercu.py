from flask import abort, send_file

import web


def apercu(jid, vue):
    """Petite image d'une photo « avant » ou « apres » le détourage, faite pendant la conversion (images._enlever_fond)."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done" or t["page"] != "detourer" or vue not in ("avant", "apres"):
        abort(404)
    return send_file(t["out"].parent / f"{vue}.apercu", mimetype="image/webp")
