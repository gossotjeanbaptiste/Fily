def _couleurs_et_date(im, cible, profil, date):
    """Options d'enregistrement qui gardent le profil de couleurs et la date de prise de vue."""
    if cible not in ("png", "jpg", "webp", "avif", "tiff"):
        return {}
    # un profil ne vaut que pour ses couleurs : celui d'une image CMJN ou grise, devenue RVB, les fausserait
    gris = im.mode in ("L", "LA", "1") and cible in ("png", "tiff")
    options = {"icc_profile": profil if profil and profil[16:20] == (b"GRAY" if gris else b"RGB ") else None}
    return {**options, "exif": date} if date else options
