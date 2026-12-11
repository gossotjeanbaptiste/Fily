SORTIES_SON = {"mp3", "wav", "flac", "ogg", "m4a"}


def _possible(pistes, cible):
    """Ce qu'une sortie peut garder : la vidéo, combien de pistes audio (None : toutes), quels sous-titres en pistes,
    lesquels incruster dans l'image. Un sous-titre dessiné (Blu-ray, DVD) ne reste une piste qu'en MKV ;
    seuls les sous-titres texte s'incrustent pour l'instant."""
    textes = [p["index"] for p in pistes if p["genre"] == "sous_titre" and not p["image"]]
    tous = [p["index"] for p in pistes if p["genre"] == "sous_titre"]
    if cible in SORTIES_SON:
        return {"video": False, "audio_max": 1, "sous_titres": [], "incruster": []}
    return {
        "video": True,
        "audio_max": {"gif": 0, "avi": 1}.get(cible),
        "sous_titres": tous if cible == "mkv" else textes if cible in ("mp4", "mov", "webm") else [],
        "incruster": textes,
    }
