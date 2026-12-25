from flask import jsonify

import web


def taches():
    """Travaux encore connus du serveur : la page les retrouve quand on rouvre Fily après avoir fermé l'onglet."""
    return jsonify([{"id": jid, **{k: v for k, v in t.items() if k not in ("out", "reglages", "abandon")}}
                    for jid, t in list(web.TACHES.items()) if t["status"] != "recu" and t.get("page") not in ("lecture", "ecoute")])   # reçu ou lu, mais rien de créé : rien à reprendre
