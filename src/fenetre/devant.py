import ctypes

import fenetre


def devant():
    """Vrai si la fenêtre de Fily est celle que l'on regarde."""
    u32 = ctypes.windll.user32
    u32.GetForegroundWindow.restype = ctypes.c_void_p
    return fenetre.ETAT["poignee"] is not None and u32.GetForegroundWindow() == fenetre.ETAT["poignee"]
