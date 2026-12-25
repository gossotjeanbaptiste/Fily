import detection
import formats
from conversion import allegement, bureautique


def _decrire(ext, nom):
    """Ce que l'interface doit savoir d'un fichier dont le vrai format (ext) a été détecté par son contenu :
    sa famille, les seuls formats de sortie autorisés pour cette famille, et l'erreur à afficher s'il n'y en a aucun.
    Si l'extension est absente ou fausse, le vrai format est proposé en premier : le fichier est rendu avec la bonne."""
    declare = formats.extension(nom)
    mauvaise = bool(ext) and formats.SYNONYMES.get(declare, declare) != ext
    cibles = ([ext] if mauvaise else []) + (formats.cibles(ext) if ext else [])
    libreoffice = bureautique.soffice_exe()
    if not libreoffice:
        cibles = [c for c in cibles if c not in formats.PAR_LIBREOFFICE.get(ext, [])]
    if cibles:
        erreur = bureautique.ABSENT if formats.famille(ext) == "bureautique" and not libreoffice else None
    elif ext:
        erreur = f"Format non pris en charge par Fily ({detection.NON_PRIS_EN_CHARGE.get(ext, ext.upper())})."
    else:
        erreur = "Contenu inconnu : Fily ne reconnaît pas ce type de fichier."
    # sorties qui perdent la mise en page : l'interface le dit sous le nom du fichier
    notes = {"pdf": {"docx": "Word sans la mise en page"}}
    if not libreoffice:
        notes["docx"] = {"pdf": "PDF sans la mise en page : installez LibreOffice pour la garder"}
    return {"ext": ext, "family": formats.famille(ext) if ext else None, "targets": cibles, "declared": declare,
            "mismatch": mauvaise, "error": erreur, "notes": notes.get(ext),
            "refus_alleger": allegement.refus(ext) if ext and formats.famille(ext) else erreur}
