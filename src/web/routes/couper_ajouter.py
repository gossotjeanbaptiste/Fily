import time
import uuid

from flask import jsonify, request

import conversion
import detection
import web
from conversion import allegement, media


def couper_ajouter():
    """Reçoit la vidéo ou le son déposé sur la page Couper. Renvoie son id, sa durée en secondes et la taille de
    l'image telle qu'on la voit (null pour un son)."""
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="Aucun fichier reçu."), 400
    jid = uuid.uuid4().hex
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    try:
        entree = dossier / "entree"
        web._poser(f, entree)
        info = web._decrire(detection.detecter_fichier(entree, f.filename), f.filename)
        if info["error"] or info["family"] not in ("audio", "video"):
            raise conversion.ErreurConversion(info["error"] or "Déposez une vidéo ou un son.")
        exe = media.ffmpeg_exe()
        if not exe:
            raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de couper ce fichier.")
        source = entree.rename(dossier / f"fichier.{info['ext']}")
        entete = media._entete(exe, source)
        duree, pistes = allegement._duree(exe, source, entete), media.pistes(exe, source, entete)
    except conversion.ErreurConversion as e:
        web._effacer_tache(dossier)
        return jsonify(error=str(e)), 422
    except BaseException:
        web._effacer_tache(dossier)
        raise
    video = next((p for p in pistes if p["index"] == media._meilleure(pistes, "video")), None)
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "couper", "out": source, "duree": duree,
                       "source": f.filename, "taille": source.stat().st_size, "debut": time.time()}
    return jsonify(id=jid, duree=duree, definition=video and media._taille_affichee(entete, video))
