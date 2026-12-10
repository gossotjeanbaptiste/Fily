import os
import threading

from flask import jsonify


def quitter():
    threading.Timer(0.3, lambda: os._exit(0)).start()  # laisse partir la réponse avant de couper
    return jsonify(ok=True)
