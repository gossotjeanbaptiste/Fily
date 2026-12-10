import detection
import formats


def _decrire(ext, nom):
    """Ce que l'interface doit savoir d'un fichier dont le vrai format (ext) a été détecté par son contenu :
    sa famille, les seuls formats de sortie autorisés pour cette famille, et l'erreur à afficher s'il n'y en a aucun."""
    cibles = formats.cibles(ext) if ext else []
    if cibles:
        erreur = None
    elif ext:
        erreur = f"Format non pris en charge par Fily ({detection.NON_PRIS_EN_CHARGE.get(ext, ext.upper())})."
    else:
        erreur = "Contenu inconnu : Fily ne reconnaît pas ce type de fichier."
    declare = formats.extension(nom)
    return {"ext": ext, "family": formats.famille(ext) if ext else None, "targets": cibles, "declared": declare,
            "mismatch": bool(ext) and formats.SYNONYMES.get(declare, declare) != ext, "error": erreur}
