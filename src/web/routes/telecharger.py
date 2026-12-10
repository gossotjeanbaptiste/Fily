from flask import abort, send_file

import web


def telecharger(jid):
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done":
        abort(404)
    return send_file(t["out"], as_attachment=True, download_name=t["name"])
