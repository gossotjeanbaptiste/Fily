"""Serveur web local de Fily (Flask, 127.0.0.1 uniquement).

    creer_app.py         crée l'application et branche les routes
    _local_seulement.py  refuse les requêtes venues d'autres sites
    _decrire.py          famille, formats de sortie autorisés et erreur pour un format détecté
    routes/              une route par fichier (pages, API de conversion, téléchargements, arrêt)
"""
import threading

TACHES = {}      # id -> {status: working|done|error, progress, name, size, error, out}
TRAVAIL = None   # dossier temporaire des conversions (créé par creer_app, effacé à la fermeture)
TOUR = threading.Condition()   # file d'attente des travaux lourds (_tour)
ACTIFS = 0       # travaux lourds en cours
FILE = []        # tâches qui attendent leur tour, dans l'ordre d'arrivée (_tour)
PAUSE = False    # file en pause : aucun nouveau travail ne démarre (/api/file)
VU = 0.0         # dernière requête d'une page : un onglet suit-il encore les travaux ?
VERROU = None    # fichier .verrou de TRAVAIL, gardé ouvert : un autre Fily ne l'efface pas en nettoyant

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par web.nom
from ._local_seulement import _local_seulement  # noqa: E402,F401
from ._Requete import _Requete  # noqa: E402,F401
from ._poser import _poser  # noqa: E402,F401
from ._relier import _relier  # noqa: E402,F401
from ._decrire import _decrire  # noqa: E402,F401
from ._nettoyer_anciens import _nettoyer_anciens  # noqa: E402,F401
from ._effacer_tache import _effacer_tache  # noqa: E402,F401
from ._arreter_travaux import _arreter_travaux  # noqa: E402,F401
from ._tour import _tour  # noqa: E402,F401
from ._message_erreur import _message_erreur  # noqa: E402,F401
from ._prevenir_fin import _prevenir_fin  # noqa: E402,F401
from .creer_app import creer_app  # noqa: E402,F401
