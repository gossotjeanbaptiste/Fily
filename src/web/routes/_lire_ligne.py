def _lire_ligne(ligne):
    """La ligne de sous-titre vérifiée, ou None si elle ne tient pas debout. NaN et les infinis ne passent pas la comparaison."""
    if not isinstance(ligne, dict):
        return None
    debut, fin, texte = (ligne.get(c) for c in ("debut", "fin", "texte"))
    if type(debut) not in (int, float) or type(fin) not in (int, float) or not isinstance(texte, str) or not 0 <= debut < fin < 360_000:
        return None
    return {"debut": debut, "fin": fin, "texte": texte}
