import conversion


def _echec(detail):
    """L'erreur à lever après un échec de ffmpeg (détail rendu par media._lancer)."""
    return conversion.ErreurConversion(conversion.DISQUE_PLEIN if "No space left" in detail else "Fichier audio/vidéo illisible ou endommagé.")
