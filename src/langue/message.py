import langue


def message(texte):
    """Un message de Fily dans la langue choisie."""
    return langue._anglais("messages", texte) if langue.courante() == "en" else texte
