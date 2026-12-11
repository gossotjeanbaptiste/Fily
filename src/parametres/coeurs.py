import os

import parametres


def coeurs():
    """Cœurs qu'une conversion peut occuper, réglés par la jauge « Ménager le PC » (0 enregistré : la moitié).
    Renvoie 0 quand la jauge est au maximum : pleine puissance, aucune bride."""
    total = os.cpu_count() or 2
    choisi = min(max(parametres.lire_parametres()["coeurs"] or total // 2, 1), total)
    return 0 if choisi >= total else choisi
