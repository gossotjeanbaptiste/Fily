import detection
import formats
from conversion import bureautique


def _decrire(ext, nom):
    """Ce que l'interface doit savoir d'un fichier dont le vrai format (ext) a été détecté par son contenu :
    sa famille, les seuls formats de sortie autorisés pour cette famille, et l'erreur à afficher s'il n'y en a aucun.
    Si l'extension est absente ou fausse, le vrai format est proposé en premier : le fichier est rendu avec la bonne."""
    declare = formats.extension(nom)
    mauvaise = bool(ext) and formats.SYNONYMES.get(declare, declare) != ext
    cibles = ([ext] if mauvaise else []) + (formats.cibles(ext) if ext else [])
    if cibles:
        erreur = bureautique.ABSENT if formats.famille(ext) == "bureautique" and not bureautique.soffice_exe() else None
    elif ext:
        erreur = f"Format non pris en charge par Fily ({detection.NON_PRIS_EN_CHARGE.get(ext, ext.upper())})."
    else:
        erreur = "Contenu inconnu : Fily ne reconnaît pas ce type de fichier."
    return {"ext": ext, "family": formats.famille(ext) if ext else None, "targets": cibles, "declared": declare,
            "mismatch": mauvaise, "error": erreur}
