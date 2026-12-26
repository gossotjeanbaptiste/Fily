"""Icône de Fily près de l'horloge : montre que Fily tourne, l'ouvre ou le quitte."""
import atexit  # noqa: F401
import os  # noqa: F401  (lu par les fonctions du paquet, remplacé par les tests)
import threading  # noqa: F401
import webbrowser  # noqa: F401

ICONE = {"objet": None}

from .traduire import traduire  # noqa: E402,F401
from .demarrer import demarrer  # noqa: E402,F401
from .arreter import arreter  # noqa: E402,F401
from .quitter import quitter  # noqa: E402,F401
