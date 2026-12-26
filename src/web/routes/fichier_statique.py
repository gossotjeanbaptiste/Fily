from flask import Response, request, send_from_directory
from werkzeug.security import safe_join

import fily
import langue


def fichier_statique(nom):
    # max_age=0 : revérifié à chaque chargement (sinon, après une mise à jour, le navigateur garde l'ancien JS)
    r = send_from_directory(fily.WEB / "static", nom, max_age=0)
    if not nom.endswith(".js") or langue.courante() == "fr":
        return r
    r.close()
    with open(safe_join(str(fily.WEB / "static"), nom), encoding="utf-8") as f:
        r = Response(langue.script(f.read()), mimetype="text/javascript")
    r.cache_control.no_cache = True
    r.add_etag()   # autre empreinte que le fichier français : changer de langue recharge les scripts
    return r.make_conditional(request)
