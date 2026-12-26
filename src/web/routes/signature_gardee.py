import os

from flask import jsonify, request
from PIL import Image

import conversion
import parametres
from conversion import pdf
from web import routes


def signature_gardee():
    """La signature gardée sur ce PC, seulement si on l'a demandé : GET la donne ({image} ou null), POST la remplace, DELETE l'efface."""
    fichier = parametres.FICHIER.with_name("signature.png")
    if request.method == "DELETE":
        fichier.unlink(missing_ok=True)
        return "", 204
    if request.method == "POST":
        d = request.get_json(silent=True)
        try:
            image = pdf.lire_signature(d.get("image") if isinstance(d, dict) else None)
        except conversion.ErreurConversion as e:
            return jsonify(error=str(e)), 400
        fichier.parent.mkdir(parents=True, exist_ok=True)
        image.save(tmp := fichier.with_suffix(".tmp"), "PNG")
        os.replace(tmp, fichier)
        return "", 204
    try:
        with Image.open(fichier, formats=["PNG"]) as im:
            return jsonify(image=routes._adresse_png(im))
    except (OSError, SyntaxError):   # absente, ou abîmée : la page repart d'une signature vide
        return jsonify(image=None)
