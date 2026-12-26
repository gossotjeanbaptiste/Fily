import io

from flask import jsonify, request, send_file

import conversion
import web
from conversion import transcription
from web import routes


def sous_titres_apercu():
    """L'image de la vidéo pendant une ligne, avec son texte incrusté : {id, ligne, style}."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu = web.TACHES.get(d.get("id")) if isinstance(d.get("id"), str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "couper":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    ligne, style = routes._lire_ligne(d.get("ligne")), routes._lire_style(d.get("style"))
    if not ligne or not style:
        return jsonify(error="Demande illisible."), 400
    try:
        image = transcription.apercu_incruste(recu["out"], ligne, style)
    except conversion.ErreurConversion as e:
        return jsonify(error=str(e)), 422
    image.thumbnail((1280, 1280))
    octets = io.BytesIO()
    image.save(octets, "JPEG", quality=88)
    octets.seek(0)
    return send_file(octets, mimetype="image/jpeg")
