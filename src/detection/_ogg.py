def _ogg(debut, fin):
    """Conteneur Ogg : le premier paquet dit si c'est de l'Opus, du Vorbis (audio) ou du Theora (vidéo)."""
    tete = debut[:4096]
    if b"OpusHead" in tete:
        return "opus"
    return "ogv" if b"theora" in tete else "ogg"
