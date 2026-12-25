import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request

import web
from conversion import transcription
from web import routes


def _ligne(ligne):
    """La ligne vérifiée, ou None si elle ne tient pas debout. NaN et les infinis ne passent pas la comparaison."""
    if not isinstance(ligne, dict):
        return None
    debut, fin, texte = (ligne.get(c) for c in ("debut", "fin", "texte"))
    if type(debut) not in (int, float) or type(fin) not in (int, float) or not isinstance(texte, str) or not 0 <= debut < fin < 360_000:
        return None
    return {"debut": debut, "fin": fin, "texte": texte}


def sous_titres_creer():
    """Crée un fichier avec les lignes corrigées : {id, lignes, format, langue}. Une ligne vidée n'y est pas."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu = web.TACHES.get(d.get("id")) if isinstance(d.get("id"), str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "couper":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    cible, langue = d.get("format"), d.get("langue")
    lignes = [_ligne(ligne) for ligne in d["lignes"]] if isinstance(d.get("lignes"), list) else [None]
    if cible not in transcription.FORMATS or not isinstance(langue, str) or None in lignes:
        return jsonify(error="Demande illisible."), 400
    lignes = [ligne for ligne in lignes if ligne["texte"].strip()]
    if not lignes:
        return jsonify(error="Il n'y a aucun sous-titre à enregistrer."), 400
    nouveau = uuid.uuid4().hex
    dossier = web.TRAVAIL / nouveau
    dossier.mkdir()
    source, nom = dossier / recu["out"].name, Path(recu["name"]).stem
    web._relier(recu["out"], source)
    tache = {"status": "working", "progress": None, "name": f"{nom}-sous-titres.mkv" if cible == "video" else f"{nom}.{cible}",
             "page": "sous-titres", "source": recu["name"], "taille": recu["taille"], "cible": cible, "debut": time.time(),
             "reglages": {"lignes": lignes, "cible": cible, "langue": langue}}
    web.TACHES[nouveau] = tache
    threading.Thread(target=routes._executer, args=(tache, source, cible, dossier), daemon=True).start()
    return jsonify(id=nouveau)
