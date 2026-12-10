import shutil
import threading
import uuid
from pathlib import Path

from flask import jsonify, request
from werkzeug.utils import secure_filename

import detection
import web
from web import routes


def convertir():
    """Reçoit un fichier et le format voulu, vérifie le vrai format par le contenu (jamais par l'extension) et
    refuse toute conversion hors de sa famille (une image ne devient qu'une image ou un PDF, etc.)."""
    f, cible = request.files.get("file"), request.form.get("target", "")
    if not f or not f.filename:
        return jsonify(error="Aucun fichier reçu."), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    entree = dossier / "entree"
    f.save(entree)
    info = web._decrire(detection.detecter_fichier(entree, f.filename), f.filename)
    if info["error"] or cible not in info["targets"]:
        shutil.rmtree(dossier, ignore_errors=True)
        ext = (info["ext"] or "?").upper()
        return jsonify(error=info["error"] or f"Ce fichier est un {ext} : il ne peut pas devenir un {cible.upper() or '?'}."), 422
    base = Path(f.filename).stem
    # le fichier prend sa vraie extension ; secure_filename retire les accents, le nom d'origine sert au téléchargement
    source = entree.rename(dossier / f"{secure_filename(base) or 'fichier'}.{info['ext']}")
    tache = {"status": "working", "progress": None, "name": f"{base}.{cible}"}
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
