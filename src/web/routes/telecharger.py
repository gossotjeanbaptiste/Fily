from flask import abort, request, send_file

import web
from web import routes


def telecharger(jid):
    t = web.TACHES.get(jid)
    if not t or t["status"] != "done":
        abort(404)
    reponse = send_file(t["out"], as_attachment=True, download_name=t["name"])
    if request.headers.get("Sec-Fetch-Dest") in ("audio", "video"):   # écouté dans la page : pas enregistré
        return reponse
    return routes._noter_envoi(reponse, [t])
