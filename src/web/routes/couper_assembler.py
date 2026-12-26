import threading
import time
import uuid
from pathlib import Path

from flask import jsonify, request

import langue
import web
from conversion import media
from web import routes


def couper_assembler():
    """Met des vidéos bout à bout : {clips: [{id, debut, fin, tour, place}], cadrage, son}. id : vidéo reçue par
    /api/couper/ajouter ; tour : 0, 90, 180 ou 270 degrés à droite ; place : partie gardée par le cadrage, de 0 à 1."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    demande, cadrage, son = d.get("clips"), d.get("cadrage"), d.get("son")
    if not isinstance(demande, list) or not demande or not isinstance(cadrage, str) or cadrage not in media.CADRAGES or not isinstance(son, str) or son not in media.SONS:
        return jsonify(error="Demande illisible."), 400
    recus, clips = [], []
    for c in demande:
        jid, debut, fin, tour, place = (c.get(k) for k in ("id", "debut", "fin", "tour", "place")) if isinstance(c, dict) else [None] * 5
        recu = web.TACHES.get(jid) if isinstance(jid, str) else None
        if not recu or recu["status"] != "recu" or recu["page"] != "couper":
            return jsonify(error="Une des vidéos n'est plus là : déposez-la à nouveau."), 409
        if type(tour) is not int or tour not in media.TOURS or type(place) not in (int, float) or not 0 <= place <= 1:
            return jsonify(error="Demande illisible."), 400
        if not routes._passage_valide(recu, debut, fin):
            return jsonify(error="Passage impossible : la fin doit venir après le début, dans la durée du fichier."), 400
        recus.append(recu)
        clips.append({"debut": debut, "fin": fin, "tour": tour, "place": place})
    nouveau = uuid.uuid4().hex
    dossier = web.TRAVAIL / nouveau
    sources = dossier / "sources"
    sources.mkdir(parents=True)
    for i, (recu, clip) in enumerate(zip(recus, clips)):   # sous un second nom : retirer une vidéo de la page n'arrête pas le travail
        clip["source"] = sources / f"{i}{recu['out'].suffix}"
        web._relier(recu["out"], clip["source"])
    seule = len(recus) == 1
    tache = {"status": "working", "progress": None, "name": f"{Path(recus[0]['name']).stem}-{'coupe' if seule else 'assemble'}.mp4", "page": "assembler",
             "source": recus[0]["name"] if seule else langue.message(f"{len(recus)} vidéos"), "taille": sum(r["taille"] for r in recus), "cible": "mp4", "debut": time.time(),
             "reglages": {"clips": clips, "cadrage": cadrage, "son": son}}
    web.TACHES[nouveau] = tache
    threading.Thread(target=routes._executer, args=(tache, sources, "mp4", dossier), daemon=True).start()
    return jsonify(id=nouveau)
