def _poser_apercus(dossier, avant, apres):
    """Deux petites images pour la page, avant.apercu et apres.apercu (WEBP) : tout navigateur les affiche, même quand
    la photo est un HEIC ou un RAW, ou le résultat un PDF."""
    for nom, vue in ("avant", avant), ("apres", apres):
        vue = vue.copy()
        vue.thumbnail((1600, 1600))
        (vue if vue.mode in ("RGB", "RGBA") else vue.convert("RGBA")).save(dossier / f"{nom}.apercu", "WEBP", quality=90)
