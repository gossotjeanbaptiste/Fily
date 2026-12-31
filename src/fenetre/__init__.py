"""Fenêtre de Fily : la page dans le moteur web de Windows (WebView2), sans onglet ni barre d'adresse.
Sans WebView2 (ou sans pywebview), Fily s'ouvre dans le navigateur."""
import threading

ETAT = {"fenetre": None, "poignee": None}   # fenêtre pywebview et sa poignée Windows ; None : navigateur
PRETE = threading.Event()                   # la fenêtre est à l'écran : sa poignée est connue

from ._taille import _taille  # noqa: E402,F401
from ._fermer import _fermer  # noqa: E402,F401
from ._moteur_pret import _moteur_pret  # noqa: E402,F401
from ._moteur_absent import _moteur_absent  # noqa: E402,F401
from .preparer import preparer  # noqa: E402,F401
from .ouvrir import ouvrir  # noqa: E402,F401
from .montrer import montrer  # noqa: E402,F401
from .rappeler import rappeler  # noqa: E402,F401
from .devant import devant  # noqa: E402,F401
