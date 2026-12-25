import conversion


def _nom_sur(nom):
    """Chemin d'une entrée, ou une erreur s'il sort de l'archive (« ../ », « C:/ ») : l'extraire écraserait un fichier du PC."""
    nom = nom.replace("\\", "/")
    parts = [p for p in nom.split("/") if p not in ("", ".")]
    if ".." in parts or nom.startswith("/") or nom[1:2] == ":":
        raise conversion.ErreurConversion("Cette archive contient un chemin dangereux : Fily refuse de la convertir.")
    return "/".join(parts)
