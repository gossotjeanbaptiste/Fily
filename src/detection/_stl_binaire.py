def _stl_binaire(debut, taille):
    """STL binaire : en-tête libre de 80 octets, nombre de triangles, puis 50 octets par triangle. Pas de signature :
    seule la taille exacte du fichier le reconnaît (None si la taille n'est pas connue)."""
    if not taille or len(debut) < 84:
        return None
    triangles = int.from_bytes(debut[80:84], "little")
    return "stl" if triangles and taille == 84 + 50 * triangles else None
