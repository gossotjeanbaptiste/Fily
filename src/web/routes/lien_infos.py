from flask import jsonify, request

import conversion
import telechargement


def lien_infos():
    """Ce que contient un lien collé (vidéo, son ou playlist), avant de le télécharger."""
    url = str((request.get_json(silent=True) or {}).get("url", "")).strip()
    erreur = telechargement.valider_lien(url)
    if erreur:
        return jsonify(error=erreur), 400
    try:
        return jsonify(telechargement.infos(url))
    except conversion.ErreurConversion as e:
        return jsonify(error=str(e)), 422
