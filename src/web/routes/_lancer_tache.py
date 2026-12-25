import threading
import time
import uuid

from flask import jsonify

import web
from web import routes


def _lancer_tache(recu, page, nom, cible, /, **reglages):
    """Lance le travail d'une page sur un fichier déjà reçu (recu, sa tâche) : {id}, suivi par /api/job/<id>. Le fichier est
    repris sous un second nom : le retirer de la page n'arrête pas le travail."""
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    source = dossier / recu["out"].name
    web._relier(recu["out"], source)
    tache = {"status": "working", "progress": None, "name": nom, "page": page, "source": recu["name"], "taille": recu["taille"],
             "cible": cible, "debut": time.time(), "reglages": reglages}
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
