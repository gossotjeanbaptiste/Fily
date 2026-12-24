from conversion import donnees


def ecrire_xlsx(lignes, sortie):
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE as INTERDITS

    def texte(v):   # Excel refuse les caractères de contrôle, invisibles
        return INTERDITS.sub("", v) if isinstance(v, str) else v
    classeur = Workbook()
    feuille = classeur.active
    cols = donnees._colonnes(lignes)
    feuille.append([texte(c) for c in cols])
    for ligne in lignes:
        feuille.append([texte(donnees._cellule(ligne.get(c))) for c in cols])
    for rangee in feuille.iter_rows():
        for cellule in rangee:
            if cellule.data_type == "f":   # openpyxl fait une formule de tout texte en « = » : ici, ce n'est que du texte
                cellule.data_type = "s"
    classeur.save(sortie)
