import contextlib

import conversion
import parametres
import web


@contextlib.contextmanager
def _tour(tache):
    """File d'attente du serveur, dans l'ordre d'arrivée : autant de travaux lourds à la fois que
    parametres.fichiers(), aucun nouveau pendant une pause (web.PAUSE). tache["attente"] : sa place (1, 2…), ou False.
    Tenue ici et non dans la page : les fichiers déjà envoyés passent même si l'onglet est fermé."""
    with web.TOUR:
        web.FILE.append(tache)
        tache["attente"] = len(web.FILE)
        try:
            while web.PAUSE or web.FILE[0] is not tache or web.ACTIFS >= parametres.fichiers():
                if tache.get("abandon"):   # retiré de la liste en attendant : jamais converti
                    raise conversion.ErreurConversion("Retiré de la liste.")
                web.TOUR.wait(timeout=5)   # timeout : relit les réglages s'ils changent pendant l'attente
            web.ACTIFS += 1
        finally:
            web.FILE.remove(tache)
            tache["attente"] = False
            for place, autre in enumerate(web.FILE, 1):
                autre["attente"] = place
            web.TOUR.notify_all()   # le suivant de la file peut avoir une place libre
    try:
        yield
    finally:
        with web.TOUR:
            web.ACTIFS -= 1
            web.TOUR.notify_all()
