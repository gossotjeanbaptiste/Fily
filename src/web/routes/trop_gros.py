from flask import jsonify


def trop_gros(_erreur):
    """Envoi plus gros que la limite (413) : message clair au lieu de la page d'erreur de Flask."""
    return jsonify(error="Fichier de plus de 8 Go : la limite se désactive dans les Paramètres."), 413
