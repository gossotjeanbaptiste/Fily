import io

from flask import abort, send_file

import conversion
import web
from conversion import allegement, media


def couper_image(jid, instant):
    """L'image d'une vidéo reçue à cet instant (secondes), pour celles que le navigateur ne sait pas lire."""
    t = web.TACHES.get(jid)
    if not t or t["status"] != "recu" or t["page"] != "couper":
        abort(404)
    try:
        image = allegement._vue_video(media.ffmpeg_exe(), t["out"], instant)
    except conversion.ErreurConversion:   # un son n'a pas d'image
        abort(404)
    image.thumbnail((1280, 1280))
    octets = io.BytesIO()
    image.save(octets, "JPEG", quality=85)
    octets.seek(0)
    return send_file(octets, mimetype="image/jpeg")
