import time
import uuid

from flask import jsonify, request
from PIL import Image

import conversion
import detection
import formats
import web
from conversion import images, retouche


def retoucher_ajouter():
    """Reçoit l'image déposée sur la page Retoucher. Renvoie son id, sa taille en pixels (redressée) et le format conseillé."""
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
        if info["error"] or info["family"] != "image":
            raise conversion.ErreurConversion(info["error"] or "Déposez une image.")
        source = entree.rename(dossier / f"fichier.{info['ext']}")
        im, animee = images._charger(source)
        if animee:
            im.close()   # sinon Windows garde le fichier, et son dossier ne s'efface pas
            raise conversion.ErreurConversion("Fily ne retouche qu'une image fixe, pas une animation ni un TIFF de plusieurs pages.")
        taille = im.size
        vue = images._adapter(im, "png").convert("RGBA")
        im.close()
        ext = formats.SYNONYMES.get(info["ext"], info["ext"])
        conseil = ext if ext in retouche.SORTIES else "png" if vue.getchannel("A").getextrema()[0] < 255 else "jpg"
        vue.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        vue.save(dossier / "vue.png")
    except conversion.ErreurConversion as e:
        web._effacer_tache(dossier)
        return jsonify(error=web._message_erreur(e, "")), 422
    except BaseException:
        web._effacer_tache(dossier)
        raise
    web.TACHES[jid] = {"status": "recu", "name": f.filename, "page": "retoucher", "out": source, "pixels": taille,
                       "source": f.filename, "taille": source.stat().st_size, "debut": time.time()}
    return jsonify(id=jid, largeur=taille[0], hauteur=taille[1], format=conseil)
