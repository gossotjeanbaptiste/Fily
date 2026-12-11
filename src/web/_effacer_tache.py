import shutil

import web


def _effacer_tache(dossier):
    """Oublie une tâche et efface son dossier temporaire (fichier reçu, converti ou téléchargé)."""
    web.TACHES.pop(dossier.name, None)
    shutil.rmtree(dossier, ignore_errors=True)
