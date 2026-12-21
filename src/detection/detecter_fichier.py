import detection


def detecter_fichier(chemin, nom):
    """detecter() sur un fichier du disque : lit son début et sa fin."""
    with open(chemin, "rb") as f:
        debut = f.read(detection.TAILLE)
        f.seek(0, 2)
        taille = f.tell()
        f.seek(max(taille - detection.TAILLE, len(debut)))
        fin = f.read()
    return detection.detecter(debut, fin, nom, taille)
