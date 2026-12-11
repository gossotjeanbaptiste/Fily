import threading

from flask import jsonify

import icone_tache


def quitter():
    threading.Timer(0.3, icone_tache.quitter).start()  # laisse partir la réponse avant de couper
    return jsonify(ok=True)
