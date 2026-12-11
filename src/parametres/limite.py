import parametres


def limite(valeurs=None):
    """Taille maximale d'un fichier envoyé, en octets ; None si la limite est désactivée dans les Paramètres."""
    return None if (valeurs or parametres.lire_parametres())["sans_limite"] else parametres.LIMITE
