from conversion import transcription


def modeles_presents():
    """Modèles déjà sur ce PC : la page annonce le téléchargement des autres."""
    return [nom for nom, (fichier, _, _) in transcription.MODELES.items() if (transcription.DOSSIER / fichier).exists()]
