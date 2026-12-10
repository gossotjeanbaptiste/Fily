import formats
from conversion import donnees


def convertir_donnees(source, sortie, cible):
    lire = {"csv": donnees.lire_csv, "json": donnees.lire_json, "xlsx": donnees.lire_xlsx}[formats.extension(source.name)]
    ecrire = {"csv": donnees.ecrire_csv, "json": donnees.ecrire_json, "xlsx": donnees.ecrire_xlsx}[cible]
    ecrire(lire(source), sortie)
