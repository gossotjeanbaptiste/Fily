import conversion
import formats
from conversion import allegement, images

NOMS = {"image": "d'image", "video": "de vidéo", "audio": "de son"}


def alleger(source, dossier, progression, poids, acceptes, cote=None, reduire=True):
    """Page Alléger : (fichier, bilan) du fichier le moins abîmé qui respecte ce qu'un site demande. Un fichier déjà conforme
    est rendu tel quel. acceptes : formats acceptés, toutes familles mêlées."""
    ext = formats.extension(source.name)
    famille, sons = formats.famille(ext), {}
    if allegement.refus(ext):
        raise conversion.ErreurConversion(allegement.refus(ext))
    if famille == "video":
        sons = {"sons": [f for f in allegement.ACCEPTES["audio"] if f in acceptes]}
    if famille in allegement.ACCEPTES:
        acceptes = [f for f in allegement.ACCEPTES[famille] if f in acceptes]
        if not acceptes:
            raise conversion.ErreurConversion(f"Cochez au moins un format {NOMS[famille]}.")
        fonction = {"image": images.alleger_image, "video": allegement.alleger_video, "audio": allegement.alleger_son}[famille]
    else:
        fonction = {"pdf": allegement.alleger_pdf, "stl": allegement.alleger_stl}.get(ext, allegement.alleger_office)
    return fonction(source, dossier, progression, poids, acceptes, cote=cote, reduire=reduire, **sons)
