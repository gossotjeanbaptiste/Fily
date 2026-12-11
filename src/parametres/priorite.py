import sys

import parametres

SOUS_LA_NORMALE = 0x4000   # BELOW_NORMAL_PRIORITY_CLASS : Windows sert d'abord les autres programmes


def priorite():
    """Drapeau de priorité des programmes lancés par Fily (ffmpeg, yt-dlp, fily-unreal) : sous la normale tant que
    la jauge « Ménager le PC » n'est pas au maximum. Les programmes qu'ils lancent eux-mêmes en héritent."""
    return SOUS_LA_NORMALE if sys.platform == "win32" and parametres.coeurs() else 0
