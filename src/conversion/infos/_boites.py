def _boites(octets, debut, fin):
    """Boîtes d'un fichier HEIC ou AVIF entre deux positions : (genre, début de la boîte, début du contenu, fin)."""
    while debut + 8 <= fin:
        taille, contenu = int.from_bytes(octets[debut:debut + 4], "big"), debut + 8
        if taille == 1:
            taille, contenu = int.from_bytes(octets[debut + 8:debut + 16], "big"), debut + 16
        arrivee = debut + taille if taille else fin   # 0 : jusqu'au bout
        if arrivee < contenu or arrivee > fin:
            return
        yield bytes(octets[debut + 4:debut + 8]), debut, contenu, arrivee
        debut = arrivee
