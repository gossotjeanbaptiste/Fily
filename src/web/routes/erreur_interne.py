from flask import jsonify

import web


def erreur_interne(e):
    """Erreur inattendue d'une route (disque plein pendant un envoi…) : Flask l'a déjà notée dans le journal."""
    return jsonify(error=web._message_erreur(e.original_exception or e, "Erreur inattendue de Fily.")), 500
