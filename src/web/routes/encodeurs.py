from flask import jsonify

from conversion import media


def encodeurs():
    """Codecs vidéo que la carte graphique de ce PC sait encoder (page Paramètres) ; vide sans carte compatible.
    pilote_ancien : rien ne marche, et c'est le pilote NVIDIA qui est en cause."""
    codecs = media.codecs_carte()
    return jsonify(carte=codecs, pilote_ancien=not codecs and media.pilote_ancien())
