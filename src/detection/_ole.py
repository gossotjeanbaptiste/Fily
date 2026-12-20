NOMS = ((b"__substg1.0_", "msg"), (b"Workbook", "xls"), (b"Book", "xls"), (b"WordDocument", "doc"),
        (b"PowerPoint Document", "ppt"))


def _ole(debut, fin):
    """Fichier OLE (Office 97 à 2003, Outlook) : les noms de ses flux, écrits en UTF-16 dans son répertoire, disent si
    c'est un classeur Excel, un e-mail Outlook, un document Word ou une présentation."""
    contenu = debut + fin
    # shortcut: le répertoire est cherché au début et à la fin seulement ; au milieu d'un gros fichier, il reste « doc »
    for nom, ext in NOMS:
        if nom.decode().encode("utf-16-le") in contenu:
            return ext
    return "doc"
