from conversion import media


def _defaut(pistes, cible):
    """Choix quand on ne touche à rien : la meilleure vidéo, la piste audio marquée « par défaut » dans le fichier
    (sinon la meilleure), et tous les sous-titres que la sortie sait garder en pistes, sans incrustation."""
    possible = media._possible(pistes, cible)
    audio = next((p["index"] for p in pistes if p["genre"] == "audio" and p["defaut"]), None)
    audio = audio if audio is not None else media._meilleure(pistes, "audio")
    return {"video": media._meilleure(pistes, "video") if possible["video"] else None,
            "audio": [audio] if audio is not None and possible["audio_max"] != 0 else [],
            "sous_titres": list(possible["sous_titres"]), "incruster": None}
