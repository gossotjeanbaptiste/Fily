import re
import threading
import time
import uuid

from flask import jsonify, request

import telechargement
import web
from web import routes


def lien_telecharger():
    """Lance le téléchargement d'un lien dans le format, la qualité et les images par seconde choisis ;
    suivi par /api/job/<id>."""
    d = request.get_json(silent=True) or {}
    url, cible, hauteur, fps = str(d.get("url", "")).strip(), d.get("target"), d.get("height"), d.get("fps")
    erreur = telechargement.valider_lien(url)
    if not erreur and cible not in telechargement.VIDEO + telechargement.AUDIO:
        erreur = "Format non proposé pour un lien."
    if not erreur and hauteur is not None and not (type(hauteur) is int and 0 < hauteur <= 10000):
        erreur = "Qualité invalide."
    if not erreur and fps is not None and not (type(fps) is int and 0 < fps <= 1000):
        erreur = "Nombre d'images par seconde invalide."
    if erreur:
        return jsonify(error=erreur), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    titre = re.sub(r'[\\/:*?"<>|\s\x00-\x1f]+', " ", str(d.get("title") or "video")).strip()[:150] or "video"
    tache = {"status": "working", "progress": None, "name": f"{titre}.{cible}", "page": "lien",
             "url": url, "titre": titre, "cible": cible, "debut": time.time()}
    web.TACHES[jid] = tache
    threading.Thread(target=routes._telecharger_lien, args=(tache, url, cible, hauteur, fps, dossier), daemon=True).start()
    return jsonify(id=jid)
