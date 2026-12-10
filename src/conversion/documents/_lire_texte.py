def _lire_texte(source):
    """Contenu d'un fichier texte, en UTF-8 ou à défaut en Windows-1252."""
    brut = source.read_bytes()
    try:
        return brut.decode("utf-8-sig")
    except UnicodeDecodeError:
        return brut.decode("cp1252", errors="replace")
