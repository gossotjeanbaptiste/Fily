def _ps(texte):
    """Chaîne PowerShell entre apostrophes (une apostrophe s'écrit '')."""
    return "'" + str(texte).replace("'", "''") + "'"
