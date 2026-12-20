import conversion
from conversion import donnees


def lire_xls(source):
    """Lignes de la première feuille d'un ancien classeur Excel (.xls, Excel 97 à 2003)."""
    import xlrd
    try:
        classeur = xlrd.open_workbook(source, on_demand=True)
        feuille = classeur.sheet_by_index(0)
    except Exception as e:
        raise conversion.ErreurConversion("Classeur Excel (.xls) illisible.") from e

    def valeur(c):
        if c.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK, xlrd.XL_CELL_ERROR):
            return None
        if c.ctype == xlrd.XL_CELL_DATE:
            return xlrd.xldate_as_datetime(c.value, classeur.datemode)
        if c.ctype == xlrd.XL_CELL_BOOLEAN:
            return bool(c.value)
        if c.ctype == xlrd.XL_CELL_NUMBER and c.value.is_integer():
            return int(c.value)   # Excel range tout nombre en flottant : 104000 et non 104000.0
        return c.value
    return donnees._en_lignes(tuple(valeur(c) for c in feuille.row(i)) for i in range(feuille.nrows))
