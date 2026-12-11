import conversion
from conversion import donnees


def lire_xlsx(source):
    """Lignes de la première feuille d'un classeur ; la première ligne donne les noms de colonnes."""
    from openpyxl import load_workbook
    try:
        feuille = load_workbook(source, read_only=True, data_only=True).worksheets[0]
    except Exception as e:
        raise conversion.ErreurConversion("Classeur Excel illisible.") from e
    lignes = feuille.iter_rows(values_only=True)
    entete = donnees._noms_uniques([str(h) if h is not None else f"colonne_{i + 1}" for i, h in enumerate(next(lignes, []))])
    return [dict(zip(entete, r)) for r in lignes if any(v is not None for v in r)]
