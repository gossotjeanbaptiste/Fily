import shutil
import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request
from werkzeug.utils import secure_filename

import detection
import web
from web import routes


def convertir():
    """Reçoit un fichier (ou l'id d'un téléchargement par lien terminé, champ job) et le format voulu, vérifie le
    vrai format par le contenu (jamais par l'extension) et refuse toute conversion hors de sa famille (une image ne devient qu'une image ou un PDF, etc.)."""
    f, cible = request.files.get("file"), request.form.get("target", "")
    lien = web.TACHES.get(request.form.get("job", ""))
    deja_la = lien["out"] if lien and lien.get("status") == "done" and lien.get("detected") else None
    if deja_la:  # fichier venu d'un lien, déjà sur le PC
        nom = lien["name"]
    elif f and f.filename:
        nom = f.filename
    else:
        return jsonify(error="Aucun fichier reçu."), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    entree = dossier / "entree"
    shutil.copyfile(deja_la, entree) if deja_la else f.save(entree)
    info = web._decrire(detection.detecter_fichier(entree, nom), nom)
    if info["error"] or cible not in info["targets"]:
        shutil.rmtree(dossier, ignore_errors=True)
        ext = (info["ext"] or "?").upper()
        return jsonify(error=info["error"] or f"Ce fichier est un {ext} : il ne peut pas devenir un {cible.upper() or '?'}."), 422
    base = Path(nom).stem
    # le fichier prend sa vraie extension ; secure_filename retire les accents, le nom d'origine sert au téléchargement
    source = entree.rename(dossier / f"{secure_filename(base) or 'fichier'}.{info['ext']}")
    tache = {"status": "working", "progress": None, "name": f"{base}.{cible}", "page": "convertir",
             "source": nom, "taille": source.stat().st_size, "cible": cible, "debut": time.time()}
    if info["family"] == "unreal":
        erreur = routes._preparer_unreal(source, tache)
        if erreur:
            shutil.rmtree(dossier, ignore_errors=True)
            return jsonify(error=erreur), 422
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
