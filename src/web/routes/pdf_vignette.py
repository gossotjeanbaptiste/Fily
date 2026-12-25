import io

from flask import abort, request, send_file

import web
from conversion import pdf


def pdf_vignette(jid, rang):
    """Petite image d'une page d'un fichier déposé sur la page PDF ; ?grand=1 : assez grande pour la lire (page Texte)."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "recu" or t["page"] != "pdf" or rang >= t["pages"]:
        abort(404)
    doc = pdf._ouvrir(t["out"])
    try:
        image = pdf._image(doc, rang, cote=1600 if request.args.get("grand") else 360)
    finally:
        pdf._fermer(doc)
    octets = io.BytesIO()
    image.convert("RGB").save(octets, "WEBP", quality=80)
    octets.seek(0)
    return send_file(octets, mimetype="image/webp", max_age=3600)   # une page ne change jamais
