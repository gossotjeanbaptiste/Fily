import ctypes


def _taille():
    """Largeur et hauteur de départ, en pixels avant agrandissement de Windows : elles tiennent sur un petit écran."""
    u32 = ctypes.windll.user32
    echelle = u32.GetDpiForSystem() / 96
    large, haut = (u32.GetSystemMetrics(m) / echelle for m in (16, 17))   # écran sans la barre des tâches ni le titre
    return min(1280, int(large * 0.95)), min(860, int(haut * 0.95))
