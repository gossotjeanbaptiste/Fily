import contextlib

import conversion
import parametres
import web


@contextlib.contextmanager
def _tour(tache):
    """File d'attente du serveur : un travail lourd à la fois tant que la jauge Ménager le PC bride, deux sinon.
    Tenue ici et non dans la page : les fichiers déjà envoyés passent même si l'onglet est fermé."""
    # shortcut: l'ordre de passage n'est pas garanti (Condition), à revoir si une vraie file ordonnée devient utile
    with web.TOUR:
        tache["attente"] = True
        while web.ACTIFS >= (1 if parametres.coeurs() else 2):
            if tache.get("abandon"):   # retiré de la liste en attendant : jamais converti
                raise conversion.ErreurConversion("Retiré de la liste.")
            web.TOUR.wait(timeout=5)   # timeout : relit la jauge si elle change pendant l'attente
        web.ACTIFS += 1
        tache["attente"] = False
    try:
        yield
    finally:
        with web.TOUR:
            web.ACTIFS -= 1
            web.TOUR.notify_all()
