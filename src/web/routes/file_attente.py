from flask import jsonify, request

import web


def file_attente():
    """GET : la file est-elle en pause ? POST {pause: bool} : met la file en pause ou la relance.
    En pause, ce qui tourne finit ; rien de nouveau ne démarre."""
    if request.method == "POST":
        pause = (request.get_json(silent=True) or {}).get("pause")
        if not isinstance(pause, bool):
            return jsonify(error="Réglage de pause illisible."), 400
        with web.TOUR:
            web.PAUSE = pause
            web.TOUR.notify_all()   # reprise : la file repart tout de suite
    return jsonify(pause=web.PAUSE)
