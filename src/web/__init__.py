"""Serveur web local de Fily (Flask, 127.0.0.1 uniquement).

    creer_app.py         crée l'application et branche les routes
    _local_seulement.py  refuse les requêtes venues d'autres sites
    _decrire.py          famille, formats de sortie autorisés et erreur pour un format détecté
    routes/              une route par fichier (pages, API de conversion, téléchargements, arrêt)
"""
TACHES = {}      # id -> {status: working|done|error, progress, name, size, error, out}
TRAVAIL = None   # dossier temporaire des conversions (créé par creer_app, effacé à la fermeture)
VERROU = None    # fichier .verrou de TRAVAIL, gardé ouvert : un autre Fily ne l'efface pas en nettoyant

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par web.nom
from ._local_seulement import _local_seulement  # noqa: E402,F401
from ._decrire import _decrire  # noqa: E402,F401
from ._nettoyer_anciens import _nettoyer_anciens  # noqa: E402,F401
from ._effacer_tache import _effacer_tache  # noqa: E402,F401
from .creer_app import creer_app  # noqa: E402,F401
