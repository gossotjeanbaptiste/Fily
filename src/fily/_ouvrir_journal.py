import logging
from logging.handlers import RotatingFileHandler

import fily


def _ouvrir_journal():
    """Erreurs notées dans journal.txt, sur ce PC : 500 Ko, plus l'ancien fichier de même taille."""
    try:
        fily.JOURNAL.parent.mkdir(parents=True, exist_ok=True)
        fichier = RotatingFileHandler(fily.JOURNAL, maxBytes=500_000, backupCount=1, encoding="utf-8")
    except OSError:   # dossier refusé : Fily marche sans journal
        return
    fichier.setLevel(logging.WARNING)   # sur le fichier : werkzeug y écrirait sinon chaque requête
    fichier.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
    logging.getLogger().addHandler(fichier)
