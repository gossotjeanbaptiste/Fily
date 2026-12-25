import time
import uuid

from flask import jsonify, request

import conversion
import detection
import web
from conversion import pdf


def pdf_ajouter():
    """Reçoit un PDF ou une image déposé sur la page PDF, avec son mot de passe s'il en a un (champ mot_de_passe).
    Renvoie son id et la taille de chaque page, ou protege: true s'il faut un mot de passe."""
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
        if info["error"] or info["family"] not in ("pdf", "image"):
            raise conversion.ErreurConversion(info["error"] or "Déposez un PDF ou une image. Pour un autre document, passez d'abord par la page Convertir.")
        source = entree.rename(dossier / f"fichier.{info['ext']}")
        taille = source.stat().st_size
        pret, tailles, signe = pdf.preparer_pdf(source, info["family"], request.form.get("mot_de_passe"))
    except conversion.ErreurConversion as e:
        web._effacer_tache(dossier)
        return jsonify(error=web._message_erreur(e, ""), protege=isinstance(e, pdf._Protege)), 422
    except BaseException:
        web._effacer_tache(dossier)
        raise
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "pdf", "out": pret, "pages": len(tailles),
                       "source": f.filename, "taille": taille, "debut": time.time()}
    return jsonify(id=jid, pages=tailles, signe=signe)
