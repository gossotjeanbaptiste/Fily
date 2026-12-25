from flask import abort, send_file

import web


def apercu(jid, vue):
    """Petite image d'une photo « avant » ou « apres » le détourage ou l'allègement, faite pendant le travail (images._poser_apercus)."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done" or t["page"] not in ("detourer", "alleger") or vue not in ("avant", "apres"):
        abort(404)
    if not t.get("bilan", {}).get("apercu", True):   # un son, un document : rien à montrer
        abort(404)
    return send_file(t["out"].parent / f"{vue}.apercu", mimetype="image/webp")
