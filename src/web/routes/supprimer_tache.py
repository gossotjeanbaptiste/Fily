from flask import abort

import web


def supprimer_tache(jid):
    """Fichier retiré de la liste : son dossier temporaire est effacé (dès la fin du travail s'il est en cours)."""
    tache = web.TACHES.get(jid) or abort(404)
    if tache["status"] == "working":
        tache["abandon"] = True   # _executer et _telecharger_lien l'effacent en finissant
    else:
        web._effacer_tache(web.TRAVAIL / jid)
    return "", 204
