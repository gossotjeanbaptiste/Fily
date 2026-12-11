import os


def _poser(fichier, destination):
    """Range un fichier envoyé à destination : déplacé s'il est déjà sur le disque (web._Requete), sinon écrit."""
    nom = getattr(fichier.stream, "name", None)
    if isinstance(nom, str):
        fichier.stream.close()
        os.replace(nom, destination)
    else:
        fichier.save(destination)
