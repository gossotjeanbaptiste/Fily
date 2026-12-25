from conversion import allegement, modeles3d


def alleger_stl(source, dossier, progression, poids, acceptes=None, cote=None, reduire=True):
    """(fichier, bilan) : un STL écrit en texte devient binaire, environ cinq fois plus léger, avec les mêmes triangles."""
    bilan = allegement._bilan("stl", "stl")
    if source.stat().st_size <= poids:
        return source, bilan
    progression(None)
    sortie = dossier / f"{source.stem}-allege.stl"
    modeles3d.convertir_modele3d(source, sortie, "stl")
    if sortie.stat().st_size > poids:   # déjà binaire, ou trop de triangles
        raise allegement._impossible(poids, "le modèle", "Augmentez le poids maximum, ou convertissez-le en 3MF, plus compact.")
    bilan.update(intacte=False)
    return sortie, bilan
