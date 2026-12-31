import ctypes
import socket
import sys

import fily

DEJA = 183   # ERROR_ALREADY_EXISTS


def deja_lancee():
    """Vrai si une instance de Fily tourne déjà. Sous Windows, un verrou nommé est pris dès le lancement : il voit
    aussi un Fily qui télécharge sa mise à jour, avant d'ouvrir son port. Sinon (ou en plus), le port répond."""
    if sys.platform == "win32" and fily.VERROU["poignee"] is None:
        noyau = ctypes.WinDLL("kernel32", use_last_error=True)
        fily.VERROU["poignee"] = noyau.CreateMutexW(None, False, fily.NOM_VERROU)   # libéré par Windows à la fermeture
        if ctypes.get_last_error() == DEJA:
            return True
    with socket.socket() as s:
        s.settimeout(0.2)   # port fermé : Windows insiste 2 s avant de répondre non ; ouvert, il répond tout de suite
        return s.connect_ex((fily.HOTE, fily.PORT)) == 0
