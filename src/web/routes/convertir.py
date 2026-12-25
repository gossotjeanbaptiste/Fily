import json
import os
import shutil
import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request
from werkzeug.utils import secure_filename

import detection
import formats
import web
from conversion import allegement
from web import routes


def convertir():
    """Reçoit un fichier (ou l'id d'un téléchargement par lien terminé, champ job) et le format voulu, vérifie le
    vrai format par le contenu (jamais par l'extension) et refuse toute conversion hors de sa famille (une image ne devient qu'une image ou un PDF, etc.)."""
    f, cible = request.files.get("file"), request.form.get("target", "")
    lien = web.TACHES.get(request.form.get("job", ""))
    # fichier déjà sur le PC : venu d'un lien, ou vidéo reçue au dépôt pour lire ses pistes (/api/recevoir)
    deja_la = lien["out"] if lien and lien.get("status") in ("done", "recu") and lien.get("detected") else None
    if deja_la:
        nom = lien["name"]
    elif f and f.filename:
        nom = f.filename
    else:
        return jsonify(error="Aucun fichier reçu."), 400
    exigences = None
    if "exigences" in request.form:   # page Alléger : le format de sortie est choisi pendant le travail
        exigences, cible = routes._lire_exigences(request.form["exigences"]), "alleger"
        if not exigences:
            return jsonify(error="Exigences invalides : vérifiez le poids, les formats et les pixels."), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    entree = dossier / "entree"
    if deja_la:
        try:
            os.link(deja_la, entree)   # même fichier sous un second nom : instantané, sans place en plus
        except OSError:
            shutil.copyfile(deja_la, entree)
    else:
        web._poser(f, entree)
    info = web._decrire(detection.detecter_fichier(entree, nom), nom)
    fond = request.form.get("fond") == "1"   # page Détourer : une image sans son fond peut garder son format (PNG vers PNG)
    if exigences and info["ext"] and info["family"]:   # sans LibreOffice, un document s'allège quand même
        info["error"] = allegement.refus(info["ext"])
    elif fond and info["family"] != "image":
        info["error"] = info["error"] or "Seule une image peut être détourée."
    if info["error"] or not exigences and cible not in info["targets"] + (formats.SORTIES["image"] if fond else []):
        shutil.rmtree(dossier, ignore_errors=True)
        ext = (info["ext"] or "?").upper()
        return jsonify(error=info["error"] or f"Ce fichier est un {ext} : il ne peut pas devenir un {cible.upper() or '?'}."), 422
    base = Path(nom).stem
    # le fichier prend sa vraie extension ; secure_filename retire les accents, le nom d'origine sert au téléchargement ;
    # 80 caractères : Windows refuse par défaut un chemin de plus de 260
    source = entree.rename(dossier / f"{secure_filename(base)[:80] or 'fichier'}.{info['ext']}")
    tache = {"status": "working", "progress": None, "name": f"{base}.{cible}", "page": "convertir",
             "source": nom, "taille": source.stat().st_size, "cible": cible, "debut": time.time()}
    if fond:
        tache.update(name=f"{base}-sans-fond.{cible}", page="detourer", reglages={"fond": True})
    elif exigences:
        tache.update(name=f"{base}-allege.{info['ext']}", page="alleger", reglages=exigences)
    if info["family"] == "unreal":
        erreur = routes._preparer_unreal(source, tache)
        if erreur:
            shutil.rmtree(dossier, ignore_errors=True)
            return jsonify(error=erreur), 422
    if info["family"] == "video" and request.form.get("pistes"):
        try:
            choix = json.loads(request.form["pistes"])
        except ValueError:
            choix = None
        if not isinstance(choix, dict):
            shutil.rmtree(dossier, ignore_errors=True)
            return jsonify(error="Choix de pistes illisible."), 400
        tache["reglages"] = {"pistes": choix}   # vérifié pendant la conversion, contre les vraies pistes
    web.TACHES[jid] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=jid)
