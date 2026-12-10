import io
import zipfile
from pathlib import Path

from flask import jsonify, request, send_file

import web


def archive():
    """Tous les fichiers convertis demandés, dans un seul .zip."""
    ids = [i for i in (request.get_json(silent=True) or {}).get("ids", []) if web.TACHES.get(i, {}).get("status") == "done"]
    if not ids:
        return jsonify(error="Aucun fichier converti à télécharger."), 400
    tampon, pris = io.BytesIO(), set()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for i in ids:
            chemin, nom = web.TACHES[i]["out"], web.TACHES[i]["name"]
            base, n = Path(nom), 1
            while nom in pris:  # deux fichiers du même nom : photo.png, photo (2).png
                n += 1
                nom = f"{base.stem} ({n}){base.suffix}"
            pris.add(nom)
            z.write(chemin, nom)
    tampon.seek(0)
    return send_file(tampon, as_attachment=True, download_name="fily.zip", mimetype="application/zip")
