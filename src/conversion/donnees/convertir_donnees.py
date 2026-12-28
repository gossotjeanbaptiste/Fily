import conversion
import formats
from conversion import donnees


def convertir_donnees(source, sortie, cible, signaler=lambda champs: None):
    """signaler(champs) reçoit les champs qui ne tiennent pas dans le tableau, s'il y en a."""
    ext = formats.SYNONYMES.get(formats.extension(source.name), formats.extension(source.name))
    structure = {"json": donnees.lire_json, "yaml": donnees.lire_yaml, "toml": donnees.lire_toml, "xml": donnees.lire_xml}.get(ext)
    if structure:
        data = structure(source)
        if cible == "json":   # tout est gardé, même ce qui ne tient pas dans un tableau
            try:
                return donnees.ecrire_json(data, sortie)
            except (TypeError, ValueError, RecursionError) as e:   # clé YAML qui n'est pas un texte, ou ancre qui se contient
                raise conversion.ErreurConversion("Ce fichier contient des données qui n'existent pas en JSON.") from e
        laisses = []
        while ext == "xml" and isinstance(data, dict):   # descend jusqu'à la liste : rss, channel, item…
            enfants = [v for k, v in data.items() if not k.startswith(("@", "#"))]
            if len(enfants) != 1 or not isinstance(enfants[0], dict):
                break
            laisses += [k for k in data if k.startswith(("@", "#"))]
            data = enfants[0]
        lignes, a_cote = donnees._en_tableau(data)
        if laisses := list(dict.fromkeys(k.removeprefix("@") for k in laisses + a_cote)):
            signaler(laisses)
    else:
        lignes = {"csv": donnees.lire_csv, "tsv": donnees.lire_csv, "xlsx": donnees.lire_xlsx,
                  "xlsm": donnees.lire_xlsx, "xls": donnees.lire_xls, "ods": donnees.lire_ods}[ext](source)
    {"csv": donnees.ecrire_csv, "json": donnees.ecrire_json, "xlsx": donnees.ecrire_xlsx}[cible](lignes, sortie)
