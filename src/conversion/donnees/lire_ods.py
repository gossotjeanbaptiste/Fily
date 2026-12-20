import zipfile
import xml.etree.ElementTree as ET

import conversion
from conversion import donnees

T, O, X = ("{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}" % n for n in ("table", "office", "text"))


def lire_ods(source):
    """Lignes de la première feuille d'un classeur OpenDocument (.ods, LibreOffice), lu dans son content.xml."""
    try:
        with zipfile.ZipFile(source) as z, z.open("content.xml") as f:
            feuille = next(ET.parse(f).getroot().iter(f"{T}table"))
    except Exception as e:
        raise conversion.ErreurConversion("Classeur OpenDocument illisible.") from e
    rangees = []
    for rangee in feuille.iter(f"{T}table-row"):
        valeurs = []
        for cellule in rangee:
            if cellule.tag not in (f"{T}table-cell", f"{T}covered-table-cell"):
                continue
            v = donnees._valeur_ods(cellule, O, X)
            n = int(cellule.get(f"{T}number-columns-repeated", 1))
            valeurs += [v] * n   # cellules vides répétées jusqu'au bord de la feuille : retirées juste après
        while valeurs and valeurs[-1] is None:
            valeurs.pop()
        if valeurs:   # les rangées vides (souvent répétées un million de fois) ne servent à rien
            rangees += [tuple(valeurs)] * int(rangee.get(f"{T}number-rows-repeated", 1))
    return donnees._en_lignes(rangees)
