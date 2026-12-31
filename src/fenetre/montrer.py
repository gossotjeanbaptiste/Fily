import ctypes

import fenetre

RESTAURER = 9   # SW_RESTORE


def montrer():
    """Ramène la fenêtre devant les autres, cachée ou réduite. False s'il n'y en a pas : Fily est dans le navigateur."""
    if fenetre.ETAT["fenetre"] is None or not fenetre.PRETE.wait(15):
        return False
    fenetre.ETAT["fenetre"].show()
    u32, poignee = ctypes.windll.user32, ctypes.c_void_p(fenetre.ETAT["poignee"])
    if u32.IsIconic(poignee):
        u32.ShowWindow(poignee, RESTAURER)
    u32.SetForegroundWindow(poignee)
    return True
