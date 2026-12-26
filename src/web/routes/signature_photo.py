import uuid

from flask import jsonify, request

import conversion
import detection
import web
from conversion import pdf
from web import routes


def signature_photo():
    """Reçoit la photo d'une signature (page PDF) et renvoie la signature seule, sur fond transparent. Rien n'est gardé."""
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="Aucun fichier reçu."), 400
    dossier = web.TRAVAIL / uuid.uuid4().hex
    dossier.mkdir()
    try:
        entree = dossier / "entree"
        web._poser(f, entree)
        info = web._decrire(detection.detecter_fichier(entree, f.filename), f.filename)
        if info["error"] or info["family"] != "image":
            raise conversion.ErreurConversion(info["error"] or "Choisissez une image de votre signature.")
        return jsonify(image=routes._adresse_png(pdf.signature_depuis_photo(entree.rename(dossier / f"fichier.{info['ext']}"))))
    except conversion.ErreurConversion as e:
        return jsonify(error=web._message_erreur(e, "")), 422
    finally:
        web._effacer_tache(dossier)
