import os
import uuid
import zipfile
from pathlib import Path

from flask import jsonify, request, send_file

import web


def archive():
    """Tous les fichiers convertis demandés, dans un seul .zip.
    Écrit sur le disque (jamais en mémoire : plusieurs vidéos de 4 Go) et sans recompresser : vidéos, sons et
    images le sont déjà. Le .zip est effacé une fois envoyé."""
    # formulaire de la page (téléchargement direct sur le disque) ou JSON
    demandes = request.form.getlist("ids") or (request.get_json(silent=True) or {}).get("ids", [])
    ids = [i for i in demandes if web.TACHES.get(i, {}).get("status") == "done"]
    if not ids:
        return jsonify(error="Aucun fichier converti à télécharger."), 400
    chemin, pris = web.TRAVAIL / f"fily-{uuid.uuid4().hex}.zip", set()
    try:
        with zipfile.ZipFile(chemin, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            for i in ids:
                source, nom = web.TACHES[i]["out"], web.TACHES[i]["name"]
                base, n = Path(nom), 1
                while nom.casefold() in pris:  # deux fichiers du même nom (Windows ignore les majuscules) : photo.png, photo (2).png
                    n += 1
                    nom = f"{base.stem} ({n}){base.suffix}"
                pris.add(nom.casefold())
                z.write(source, nom)
    except BaseException:   # disque plein, fichier retiré entre-temps : pas de .zip à moitié écrit qui reste
        chemin.unlink(missing_ok=True)
        raise
    # O_TEMPORARY : Windows efface le .zip dès qu'il est refermé, envoi fini ou annulé (call_on_close ne tourne pas
    # avec send_file) ; ailleurs, un fichier ouvert reste lisible une fois effacé
    fd = os.open(chemin, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_TEMPORARY", 0))
    if not hasattr(os, "O_TEMPORARY"):
        chemin.unlink()
    reponse = send_file(os.fdopen(fd, "rb"), as_attachment=True, download_name="fily.zip", mimetype="application/zip")
    reponse.content_length = os.fstat(fd).st_size   # le navigateur affiche la progression
    if request.form.get("jeton"):   # la page attend ce cookie pour savoir que l'enregistrement commence
        reponse.set_cookie("fily-zip", request.form["jeton"], max_age=60, samesite="Strict")
    return reponse
