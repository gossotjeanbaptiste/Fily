import time
import uuid

from flask import jsonify, request

import conversion
import detection
import web
from conversion import infos


def infos_ajouter():
    """Reçoit une photo ou un PDF déposé sur la page Identifier. Renvoie son id, ses infos cachées et ce que la copie
    perdrait d'autre."""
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
        if info["ext"] not in infos.EXTENSIONS:
            raise conversion.ErreurConversion("Fily ne lit les infos cachées que des photos et des PDF.")
        source = entree.rename(dossier / f"fichier.{info['ext']}")
        trouvees, remarque = infos.lire_infos(source)
    except conversion.ErreurConversion as e:
        web._effacer_tache(dossier)
        return jsonify(error=web._message_erreur(e, "")), 422
    except BaseException:
        web._effacer_tache(dossier)
        raise
    if not trouvees:   # rien à retirer : rien à garder
        web._effacer_tache(dossier)
        return jsonify(id=None, infos=[], remarque="")
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "infos", "out": source, "source": f.filename,
                       "taille": source.stat().st_size, "debut": time.time()}
    return jsonify(id=jid, infos=trouvees, remarque=remarque)
