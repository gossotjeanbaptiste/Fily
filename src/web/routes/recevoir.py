import time
import uuid
from pathlib import Path

from flask import jsonify, request
from werkzeug.utils import secure_filename

import detection
import formats
import web
from conversion import media


def recevoir():
    """Reçoit une vidéo dès son dépôt pour lire ses pistes sur le fichier entier (l'index d'un MP4 peut être à la
    fin). La conversion reprend ensuite ce fichier (champ job de /api/convert) sans le renvoyer.
    Renvoie la description du fichier, ses pistes, la meilleure vidéo et audio, et pour chaque sortie possible
    ce qu'elle peut garder et le choix par défaut."""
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
        if info["error"] or info["family"] != "video":
            web._effacer_tache(dossier)
            return jsonify(error=info["error"] or "Seules les vidéos ont des pistes à choisir."), 422
        source = entree.rename(dossier / f"{secure_filename(Path(f.filename).stem)[:80] or 'video'}.{info['ext']}")
        exe = media.ffmpeg_exe()
        pistes = media.pistes(exe, source) if exe else []
    except BaseException:
        web._effacer_tache(dossier)
        raise
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "convertir", "out": source, "detected": info,
                       "source": f.filename, "taille": source.stat().st_size, "debut": time.time()}
    cibles = [c for c in info["targets"] if c in formats.SORTIES["video"]]
    return jsonify(id=jid, detected=info, pistes=pistes,
                   meilleure={"video": media._meilleure(pistes, "video"), "audio": media._meilleure(pistes, "audio")},
                   cibles={c: {"possible": media._possible(pistes, c), "defaut": media._defaut(pistes, c)} for c in cibles})
