from flask import jsonify

import conversion
from conversion import lecture


def texte_langues():
    """Langues que Windows sait lire sur ce PC."""
    try:
        return jsonify(lecture.langues())
    except conversion.ErreurConversion as e:
        return jsonify(error=str(e)), 422
