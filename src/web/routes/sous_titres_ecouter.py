import threading
import time
import uuid

from flask import jsonify, request

import web
from conversion import transcription
from web import routes


def sous_titres_ecouter():
    """Lance l'écoute : {id, langue, modele}. id : fichier reçu par /api/couper/ajouter. Son résultat se lit par
    /api/sous-titres/lus."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    jid, langue, modele = d.get("id"), d.get("langue"), d.get("modele")
    recu = web.TACHES.get(jid) if isinstance(jid, str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "couper":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    if langue not in ("auto", *transcription.LANGUES) or modele not in tuple(transcription.MODELES):
        return jsonify(error="Demande illisible."), 400
    nouveau = uuid.uuid4().hex
    dossier = web.TRAVAIL / nouveau
    dossier.mkdir()
    source = dossier / recu["out"].name
    web._relier(recu["out"], source)
    tache = {"status": "working", "progress": None, "name": "transcription.json", "page": "ecoute", "source": recu["name"],
             "taille": recu["taille"], "cible": "json", "debut": time.time(), "reglages": {"langue": langue, "modele": modele}}
    web.TACHES[nouveau] = tache
    threading.Thread(target=routes._executer, args=(tache, source, "json", dossier), daemon=True).start()
    return jsonify(id=nouveau)
