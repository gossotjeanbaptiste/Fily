import re
import struct

NOMS = (("Workbook", "xls"), ("Book", "xls"), ("WordDocument", "doc"), ("PowerPoint Document", "ppt"))
# racine du répertoire, à la classe de Word : le document peut contenir un tableau Excel, donc aussi un flux « Workbook »
RACINE_WORD = "Root Entry".encode("utf-16-le") + b".{60}[\x00\x06]\x09\x02\x00"


def _ole(debut, fin):
    """Fichier OLE (Office 97 à 2003, Outlook) : les noms de ses flux, écrits en UTF-16 dans son répertoire, disent si
    c'est un classeur Excel, un e-mail Outlook, un document Word ou une présentation."""
    contenu = debut + fin
    if "__substg1.0_".encode("utf-16-le") in contenu:
        return "msg"
    if re.search(RACINE_WORD, contenu, re.S):
        return "doc"
    # shortcut: le répertoire est cherché au début et à la fin seulement ; au milieu d'un gros fichier, il reste « doc »
    for nom, ext in NOMS:
        # une entrée du répertoire : le nom sur 64 octets, sa longueur, son genre (2 : flux). Le nom seul ne suffit pas :
        # un Word cite « Book » dans ses styles (Book Title) et ses polices (Franklin Gothic Book)
        brut = f"{nom}\0".encode("utf-16-le")
        if re.search(brut + b".{%d}" % (64 - len(brut)) + re.escape(struct.pack("<HB", len(brut), 2)), contenu, re.S):
            return ext
    return "doc"
