def _propre(valeur):
    """Une valeur lue dans un fichier, en une ligne de texte ; vide si elle ne dit rien."""
    if isinstance(valeur, (list, tuple)):
        return ", ".join(filter(None, (_propre(v) for v in valeur)))
    if isinstance(valeur, str):   # Pillow lit l'Exif en latin-1 alors que les appareils y écrivent de l'UTF-8
        try:
            valeur = valeur.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
    elif isinstance(valeur, bytes):
        if valeur[:8] in (b"ASCII\0\0\0", b"UNICODE\0", b"\0" * 8):   # commentaire Exif : son alphabet est écrit devant
            valeur = valeur[8:]
        valeur = valeur.decode("utf-16-le" if valeur[1:2] == b"\0" else "utf-8", errors="replace")
    return " ".join("".join(c if c.isprintable() else " " for c in str(valeur)).split())
