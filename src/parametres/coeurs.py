import os

import parametres


def coeurs():
    """Cœurs qu'une conversion vidéo peut occuper : la moitié quand « Ménager le PC » est actif, sinon 0 (tous)."""
    return max(1, (os.cpu_count() or 2) // 2) if parametres.lire_parametres()["menager"] else 0
