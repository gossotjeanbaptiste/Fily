import time
import uuid

from flask import jsonify, request
from PIL import Image

import conversion
import detection
import web
from conversion import images, pdf


def filigrane_ajouter():
    """Reçoit une image ou un PDF déposé sur la page Filigrane, ou le logo à poser (champ logo). Renvoie son id, sa
    sorte et son nombre de pages."""
    f = request.files.get("file")
    if not f or not f.filename:
        return jsonify(error="Aucun fichier reçu."), 400
    jid, en_logo = uuid.uuid4().hex, bool(request.form.get("logo"))
    dossier = web.TRAVAIL / jid
    dossier.mkdir()
    try:
        entree = dossier / "entree"
        web._poser(f, entree)
        info = web._decrire(detection.detecter_fichier(entree, f.filename), f.filename)
        if info["family"] != "image" and (en_logo or info["family"] != "pdf"):
            raise conversion.ErreurConversion("Le logo doit être une image." if en_logo else info["error"] or "Déposez une image ou un PDF.")
        source = entree.rename(dossier / f"fichier.{info['ext']}")
        taille, pages, signe = source.stat().st_size, 1, False
        if info["family"] == "pdf":
            source, tailles, signe = pdf.preparer_pdf(source, "pdf")
            pages = len(tailles)
        else:
            im, animee = images._charger(source)
            if animee and not en_logo:
                im.close()   # sinon Windows garde le fichier, et son dossier ne s'efface pas
                raise conversion.ErreurConversion("Fily ne pose un filigrane que sur une image fixe. Un TIFF de plusieurs pages se convertit d'abord en PDF.")
            vue = images._adapter(im, "png").convert("RGBA")
            vue.thumbnail((1600, 1600), Image.Resampling.LANCZOS)   # l'aperçu, ou le logo lui-même
            vue.save(dossier / "vue.png")
            source = dossier / "vue.png" if en_logo else source
    except pdf._Protege:
        web._effacer_tache(dossier)
        return jsonify(error="Ce PDF a un mot de passe. Ouvrez-le d'abord dans la page PDF pour en créer une copie sans protection."), 422
    except conversion.ErreurConversion as e:
        web._effacer_tache(dossier)
        return jsonify(error=web._message_erreur(e, "")), 422
    except BaseException:
        web._effacer_tache(dossier)
        raise
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "logo" if en_logo else "filigrane", "out": source, "pages": pages,
                       "source": f.filename, "taille": taille, "debut": time.time()}
    return jsonify(id=jid, sorte=info["family"], pages=pages, signe=signe)
