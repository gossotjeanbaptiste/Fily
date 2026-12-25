import tomllib

import conversion


def lire_toml(source):
    """Contenu d'un TOML."""
    try:
        return tomllib.loads(conversion._decoder(source.read_bytes()))
    except (ValueError, RecursionError) as e:
        raise conversion.ErreurConversion("TOML invalide.") from e
