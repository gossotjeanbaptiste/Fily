import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request

import conversion
import langue
import web
from web import routes


def filigrane_creer():
    """Crée une copie avec filigrane de chaque fichier : {ids, et les réglages}. ids : fichiers reçus par /api/filigrane/ajouter."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    ids = d.get("ids")
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids):
        return jsonify(error="Demande illisible."), 400
    recus = [web.TACHES.get(i) for i in ids]
    if not all(r and r["status"] == "recu" and r["page"] == "filigrane" for r in recus):
        return jsonify(error="Un des fichiers n'est plus là : déposez-le à nouveau."), 409
    try:
        reglages = routes._lire_filigrane(d)
    except conversion.ErreurConversion as e:
        return jsonify(error=str(e)), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    sources, fichiers = dossier / "sources", []
    sources.mkdir(parents=True)
    for i, recu in enumerate(recus):   # sous un second nom : retirer un fichier de la page n'arrête pas la création
        fichiers.append((sources / f"{i}{recu['out'].suffix}", recu["name"]))
        web._relier(recu["out"], fichiers[-1][0])
    if reglages["logo"]:
        web._relier(reglages["logo"], sources / "logo.png")
        reglages["logo"] = sources / "logo.png"
    seul = len(recus) == 1
    cible = recus[0]["out"].suffix[1:] if seul else "zip"
    tache = {"status": "working", "progress": None, "name": f"{Path(recus[0]['name']).stem}-filigrane.{cible}" if seul else "filigranes.zip",
             "page": "filigrane", "source": recus[0]["name"] if seul else langue.message(f"{len(recus)} fichiers"), "taille": sum(r["taille"] for r in recus),
             "cible": cible, "debut": time.time(), "reglages": {"fichiers": fichiers, **reglages}}
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, sources, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
