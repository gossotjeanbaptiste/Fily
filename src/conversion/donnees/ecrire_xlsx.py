from conversion import donnees


def ecrire_xlsx(lignes, sortie):
    from openpyxl import Workbook
    classeur = Workbook()
    feuille = classeur.active
    cols = donnees._colonnes(lignes)
    feuille.append(cols)
    for ligne in lignes:
        feuille.append([donnees._cellule(ligne.get(c)) for c in cols])
    classeur.save(sortie)
