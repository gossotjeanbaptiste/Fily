from pathlib import Path

from flask import jsonify, request

import web
from conversion import transcription
from web import routes


def sous_titres_creer():
    """Crée un fichier avec les lignes corrigées : {id, lignes, format, langue, style}. Une ligne vidée n'y est pas.
    style : seulement pour le format incruste (routes._lire_style)."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu = web.TACHES.get(d.get("id")) if isinstance(d.get("id"), str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "couper":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    cible, langue = d.get("format"), d.get("langue")
    lignes = [routes._lire_ligne(ligne) for ligne in d["lignes"]] if isinstance(d.get("lignes"), list) else [None]
    style = routes._lire_style(d.get("style")) if cible == "incruste" else None
    if cible not in transcription.FORMATS or not isinstance(langue, str) or None in lignes or (cible == "incruste" and not style):
        return jsonify(error="Demande illisible."), 400
    lignes = [ligne for ligne in lignes if ligne["texte"].strip()]
    if not lignes:
        return jsonify(error="Il n'y a aucun sous-titre à enregistrer."), 400
    nom = Path(recu["name"]).stem
    return routes._lancer_tache(recu, "sous-titres", {"video": f"{nom}-sous-titres.mkv", "incruste": f"{nom}-sous-titres.mp4"}.get(cible, f"{nom}.{cible}"), cible,
                                lignes=lignes, cible=cible, langue=langue, style=style)
