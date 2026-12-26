from conversion import transcription


def _lire_style(d):
    """{taille, couleur, fond, position} vérifiés, pour des sous-titres incrustés ; None si un réglage ne va pas."""
    if not isinstance(d, dict):
        return None
    taille, couleur, fond, position = (d.get(c) for c in ("taille", "couleur", "fond", "position"))
    if type(taille) not in (int, float) or not 2 <= taille <= 15 or not all(isinstance(v, str) for v in (couleur, fond, position)):
        return None
    if couleur not in transcription.COULEURS or fond not in ("contour", "bande") or position not in transcription.POSITIONS:
        return None
    return {"taille": taille, "couleur": couleur, "fond": fond, "position": position}
