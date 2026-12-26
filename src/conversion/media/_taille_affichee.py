import re


def _taille_affichee(entete, piste):
    """(largeur, hauteur) d'une piste vidéo telle qu'on la voit : une vidéo de téléphone est souvent enregistrée couchée avec
    une note qui dit de la tourner, et une vidéo de DVD a des pixels qui ne sont pas carrés."""
    bloc = re.search(rf"Stream #0:{piste['index']}\b(.*?)(?=\n\s*Stream #|\Z)", entete, re.S)[1]
    largeur, hauteur = piste["largeur"], piste["hauteur"]
    pixel = re.search(r"\bSAR (\d+):(\d+)", bloc.split("\n")[0])
    if pixel and int(pixel[1]) and int(pixel[2]):
        largeur = round(largeur * int(pixel[1]) / int(pixel[2]))
    tour = re.search(r"rotation of (-?[\d.]+) degrees", bloc)
    return (hauteur, largeur) if tour and round(float(tour[1])) % 180 else (largeur, hauteur)
