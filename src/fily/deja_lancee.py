import socket

import fily


def deja_lancee():
    """Vrai si une instance de Fily écoute déjà sur le port."""
    with socket.socket() as s:
        return s.connect_ex((fily.HOTE, fily.PORT)) == 0
