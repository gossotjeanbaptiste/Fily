import conversion
from conversion import donnees


def lire_xlsx(source):
    """Lignes de la première feuille d'un classeur Excel (XLSX, ou XLSM dont les macros sont ignorées)."""
    from openpyxl import load_workbook
    try:
        feuille = load_workbook(source, read_only=True, data_only=True).worksheets[0]
    except Exception as e:
        raise conversion.ErreurConversion("Classeur Excel illisible.") from e
    return donnees._en_lignes(feuille.iter_rows(values_only=True))
