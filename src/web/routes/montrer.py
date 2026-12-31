from flask import jsonify

import fenetre


def montrer():
    """Fily lancé une seconde fois : celui qui tourne montre sa fenêtre."""
    return jsonify(ok=fenetre.montrer())
