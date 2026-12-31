import datetime

import mise_a_jour


def _deja_tentee(version):
    """Vrai si l'installation de cette version a déjà été lancée aujourd'hui (et a donc échoué) : ne pas recommencer sans fin."""
    return mise_a_jour.ESSAI.exists() and mise_a_jour.ESSAI.read_text(encoding="utf-8") == f"{version} {datetime.date.today().isoformat()}"
