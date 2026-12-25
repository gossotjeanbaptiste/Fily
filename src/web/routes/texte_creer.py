import json
from pathlib import Path

from flask import jsonify, request

import web
from conversion import lecture
from web import routes


def texte_creer():
    """Crée un fichier avec le texte corrigé : {id, lu, textes, format}. id : fichier reçu ; lu : sa lecture ; textes : un
    par page."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu, lu = (web.TACHES.get(d.get(c)) if isinstance(d.get(c), str) else None for c in ("id", "lu"))
    if not recu or recu["status"] != "recu" or recu["page"] != "pdf" or not lu or lu["status"] != "done" or lu["page"] != "lecture":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    textes, cible = d.get("textes"), d.get("format")
    if cible not in lecture.FORMATS or not isinstance(textes, list) or len(textes) != recu["pages"] or not all(isinstance(t, str) for t in textes):
        return jsonify(error="Demande illisible."), 400
    if not any(t.strip() for t in textes):
        return jsonify(error="Il n'y a aucun texte à enregistrer."), 400
    nom = Path(recu["name"]).stem
    return routes._lancer_tache(recu, "texte", f"{nom}{'-texte' if cible == 'pdf' else ''}.{cible}", cible,
                                pages=json.loads(lu["out"].read_text(encoding="utf-8")), textes=textes, cible=cible, titre=nom)
