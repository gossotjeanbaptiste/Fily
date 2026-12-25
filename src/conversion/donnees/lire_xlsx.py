import conversion
from conversion import donnees


def lire_xlsx(source):
    """Lignes de la première feuille d'un classeur Excel (XLSX, ou XLSM dont les macros sont ignorées)."""
    from openpyxl import load_workbook
    try:
        classeur = load_workbook(source, read_only=True, data_only=True)
    except Exception as e:
        raise conversion.ErreurConversion("Classeur Excel illisible.") from e
    try:
        feuille = classeur.worksheets[0]
        feuille.reset_dimensions()   # taille notée dans le fichier, parfois fausse (« A1 ») : la croire perdrait des lignes
        return donnees._en_lignes(feuille.iter_rows(values_only=True))
    finally:
        classeur.close()   # resté ouvert, Windows refuserait d'effacer la copie temporaire
