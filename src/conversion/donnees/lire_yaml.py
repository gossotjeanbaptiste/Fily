import yaml

import conversion
from conversion import donnees


def lire_yaml(source):
    """Contenu d'un YAML ; plusieurs documents séparés par « --- » deviennent une liste."""
    try:
        documents = list(yaml.load_all(conversion._decoder(source.read_bytes()), Loader=donnees._ChargeurYaml))
    except (yaml.YAMLError, ValueError, RecursionError) as e:
        ligne = getattr(getattr(e, "problem_mark", None), "line", None)
        raise conversion.ErreurConversion("YAML invalide." if ligne is None else f"YAML invalide, vers la ligne {ligne + 1}.") from e
    return documents[0] if len(documents) == 1 else documents
