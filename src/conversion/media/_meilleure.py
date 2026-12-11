SANS_PERTE = {"flac", "truehd", "pcm_s16le", "pcm_s24le", "pcm_s32le", "pcm_f32le", "alac", "mlp"}


def _meilleure(pistes, genre):
    """Index de la piste vidéo ou audio de meilleure qualité (None s'il n'y en a pas).
    Vidéo : définition, puis images par seconde, puis débit. Audio : sans perte d'abord, puis canaux, débit, fréquence."""
    candidates = [p for p in pistes if p["genre"] == genre]
    if not candidates:
        return None
    if genre == "video":
        cle = lambda p: (p["largeur"] * p["hauteur"], p["ips"] or 0, p["debit"] or 0)   # noqa: E731
    else:
        # DTS-HD MA s'annonce « dts (DTS-HD MA) » : son profil sans perte est dans le codec complet, pas lu ici
        cle = lambda p: (p["codec"] in SANS_PERTE or p["codec"].startswith("pcm"), p["canaux"], p["debit"] or 0,   # noqa: E731
                         p["frequence"] or 0)
    return max(candidates, key=cle)["index"]
