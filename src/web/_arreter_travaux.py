import time

import web


def _arreter_travaux(delai=3):
    """Fily se ferme : abandonne les travaux en cours et attend (delai secondes au plus) l'arrêt de ffmpeg, yt-dlp ou
    LibreOffice, qui continueraient sinon tout seuls."""
    for tache in list(web.TACHES.values()):
        if tache["status"] == "working":
            tache["abandon"] = True   # vu à la prochaine nouvelle du programme, plusieurs fois par seconde
    fin = time.monotonic() + delai
    with web.TOUR:
        web.TOUR.notify_all()
        while web.ACTIFS and (reste := fin - time.monotonic()) > 0:
            web.TOUR.wait(reste)
