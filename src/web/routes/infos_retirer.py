import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request

import web
from conversion import infos
from web import routes


def infos_retirer():
    """Crée une copie sans infos cachées : {id, garder}. id : fichier reçu par /api/infos/ajouter ; garder : les sortes
    d'infos à laisser."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    jid, garder = d.get("id"), d.get("garder")
    recu = web.TACHES.get(jid) if isinstance(jid, str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "infos":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    if not isinstance(garder, list) or not all(isinstance(g, str) and g in infos.NOMS for g in garder):
        return jsonify(error="Demande illisible."), 400
    nouveau = uuid.uuid4().hex
    dossier = web.TRAVAIL / nouveau
    dossier.mkdir()
    source = dossier / recu["out"].name
    web._relier(recu["out"], source)
    ext = source.suffix[1:]
    tache = {"status": "working", "progress": None, "name": f"{Path(recu['name']).stem}-sans-infos.{ext}", "page": "infos",
             "source": recu["name"], "taille": recu["taille"], "cible": ext, "debut": time.time(), "reglages": {"garder": garder}}
    web.TACHES[nouveau] = tache
    threading.Thread(target=routes._executer, args=(tache, source, ext, dossier), daemon=True).start()
    return jsonify(id=nouveau)
