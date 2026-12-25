import json

import conversion


def lire_json(source):
    """Contenu d'un JSON."""
    try:
        return json.loads(conversion._decoder(source.read_bytes()))
    except (ValueError, RecursionError) as e:
        raise conversion.ErreurConversion("JSON invalide.") from e
