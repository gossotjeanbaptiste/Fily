import formats
from conversion import donnees


def convertir_donnees(source, sortie, cible):
    lire = {"csv": donnees.lire_csv, "tsv": donnees.lire_csv, "json": donnees.lire_json, "xlsx": donnees.lire_xlsx,
            "xlsm": donnees.lire_xlsx, "xls": donnees.lire_xls, "ods": donnees.lire_ods}[formats.extension(source.name)]
    ecrire = {"csv": donnees.ecrire_csv, "json": donnees.ecrire_json, "xlsx": donnees.ecrire_xlsx}[cible]
    ecrire(lire(source), sortie)
