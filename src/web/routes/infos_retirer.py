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
    ext = recu["out"].suffix[1:]
    return routes._lancer_tache(recu, "infos", f"{Path(recu['name']).stem}-sans-infos.{ext}", ext, garder=garder)
