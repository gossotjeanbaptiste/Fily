import os
from concurrent.futures import ThreadPoolExecutor

import parametres


def _en_parallele(travail, elements, progression):
    """[travail(e) pour chaque élément], quatre à la fois (moins si la jauge Ménager le PC le demande,
    ou si plusieurs fichiers se partagent ses cœurs) : Pillow libère Python
    pendant qu'il décode et encode. Quatre au plus, car chaque photo décodée pèse des dizaines de Mo."""
    resultats = []
    with ThreadPoolExecutor(min(4, max(1, (parametres.coeurs() or os.cpu_count() or 4) // parametres.fichiers()))) as fils:
        try:
            for resultat in fils.map(travail, elements):
                progression(None)   # la croix arrête entre deux images
                resultats.append(resultat)
        except BaseException:
            fils.shutdown(wait=False, cancel_futures=True)
            raise
    return resultats
