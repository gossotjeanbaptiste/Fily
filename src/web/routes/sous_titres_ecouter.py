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
    return routes._lancer_tache(recu, "ecoute", "transcription.json", "json", langue=langue, modele=modele)
