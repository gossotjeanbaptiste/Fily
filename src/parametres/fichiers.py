import os

import parametres


def fichiers():
    """Fichiers traités à la fois (Paramètres), jamais plus que fichiers_max. 0 enregistré : deux dès 8 cœurs, sinon un."""
    choisi = parametres.lire_parametres().get("fichiers") or (2 if (os.cpu_count() or 2) >= 8 else 1)
    return min(max(choisi, 1), parametres.fichiers_max())
