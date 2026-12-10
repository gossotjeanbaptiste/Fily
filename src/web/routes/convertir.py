import threading
import uuid
from pathlib import Path

from flask import jsonify, request
from werkzeug.utils import secure_filename

import formats
import web
from web import routes


def convertir():
    f, cible = request.files.get("file"), request.form.get("target", "")
    if not f or not f.filename:
        return jsonify(error="Aucun fichier reçu."), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    ext = formats.extension(f.filename)
    # secure_filename retire les accents : le nom d'origine sert pour le téléchargement
    source = dossier / (secure_filename(f.filename) or f"fichier.{ext}")
    if formats.extension(source.name) != ext:
        source = source.with_name(f"fichier.{ext}")
    f.save(source)
    tache = {"status": "working", "progress": None, "name": f"{Path(f.filename).stem}.{cible}"}
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
