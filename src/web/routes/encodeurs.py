from flask import jsonify

from conversion import media


def encodeurs():
    """Codecs vidéo que la carte graphique de ce PC sait encoder (page Paramètres) ; vide sans carte compatible."""
    return jsonify(carte=media.codecs_carte())
