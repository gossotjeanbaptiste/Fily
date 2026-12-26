import io

from flask import jsonify, request, send_file
from PIL import Image

import conversion
import web
from conversion import filigrane, pdf
from web import routes


def filigrane_apercu():
    """Une page avec son filigrane, telle qu'elle sera dans la copie : {id, page, et les réglages}."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu, rang = web.TACHES.get(d.get("id")) if isinstance(d.get("id"), str) else None, d.get("page")
    if not recu or recu["status"] != "recu" or recu["page"] != "filigrane":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    if type(rang) is not int or not 0 <= rang < recu["pages"]:
        return jsonify(error="Demande illisible."), 400
    try:
        reglages = routes._lire_filigrane(d)
        if recu["out"].suffix == ".pdf":
            doc = pdf._ouvrir(recu["out"])
            try:
                vue = pdf._image(doc, rang, cote=1400).convert("RGBA")
            finally:
                pdf._fermer(doc)
        else:
            with Image.open(recu["out"].with_name("vue.png")) as im:
                vue = im.convert("RGBA")
        filigrane._poser(vue, **reglages)
    except conversion.ErreurConversion as e:
        return jsonify(error=str(e)), 400
    octets = io.BytesIO()
    vue.save(octets, "WEBP", quality=85)
    octets.seek(0)
    return send_file(octets, mimetype="image/webp")
