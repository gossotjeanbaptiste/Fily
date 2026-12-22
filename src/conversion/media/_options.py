def _options(encodeur, qualite):
    """Options ffmpeg d'un encodeur de PROCESSEUR ou de CARTES, avec le niveau de qualité à la place de chaque Q."""
    options, niveaux = encodeur
    return [str(niveaux[qualite]) if o == "Q" else o for o in options]
