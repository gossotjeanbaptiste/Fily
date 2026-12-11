import os

from flask import current_app, jsonify, request

import parametres


def parametres_route():
    """GET : paramètres actuels. POST {sans_limite: bool, coeurs: int} : les enregistre et applique la limite de taille tout de suite."""
    valeurs = parametres.lire_parametres()
    if request.method == "POST":
        try:
            valeurs = parametres.ecrire_parametres(request.get_json(silent=True) or {})
        except ValueError as e:
            return jsonify(error=str(e)), 400
        except OSError:
            return jsonify(error="Impossible d'enregistrer les paramètres sur ce PC."), 500
        current_app.config["MAX_CONTENT_LENGTH"] = parametres.limite(valeurs)
    # coeurs : cœurs réellement permis (0 : pleine puissance), et non la valeur enregistrée
    return jsonify({**valeurs, "limite": parametres.limite(valeurs), "coeurs": parametres.coeurs(), "total": os.cpu_count() or 2})
