import conversion


def _lire_texte(source):
    """Contenu d'un fichier texte (UTF-16, UTF-8 ou Windows-1252)."""
    return conversion._decoder(source.read_bytes())
