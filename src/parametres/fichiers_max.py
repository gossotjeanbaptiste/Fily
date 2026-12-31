import os

import parametres


def fichiers_max():
    """Fichiers que ce PC peut traiter à la fois : la moitié de ses cœurs, sans dépasser ceux que la jauge permet.
    Sous 6 cœurs : un seul, ou deux avec 4 cœurs et la jauge au maximum."""
    total, permis = os.cpu_count() or 2, parametres.coeurs()
    if total < 6:
        return 2 if total >= 4 and not permis else 1
    return min(total // 2, permis or total)
