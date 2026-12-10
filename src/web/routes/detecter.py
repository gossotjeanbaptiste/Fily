from flask import jsonify, request

import detection
import web


def detecter():
    """Vrai format d'un fichier à partir de son début et de sa fin, envoyés par l'interface avant la conversion.
    Ce n'est qu'un aperçu : la conversion refait la détection sur le fichier complet."""
    debut = request.files["debut"].read(detection.TAILLE) if "debut" in request.files else b""
    fin = request.files["fin"].read(detection.TAILLE) if "fin" in request.files else b""
    nom = request.form.get("name", "")
    return jsonify(web._decrire(detection.detecter(debut, fin, nom), nom))
