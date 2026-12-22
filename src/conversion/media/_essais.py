from conversion import media


def _essais(codec_source, cible, reglages, incrustation=None):
    """Options vidéo à essayer l'une après l'autre, selon les Paramètres : la copie sans réencodage si elle est voulue
    et possible, puis la carte graphique si elle est choisie, et toujours le processeur en dernier recours.
    [[]] pour une sortie dont l'image ne se règle pas (son, GIF, AVI)."""
    if cible not in media.CODECS:
        return [[]]
    voulu, essais = reglages["video_codec"], []
    apple = ["-tag:v", "hvc1"] if cible in ("mp4", "mov") else []   # sans cette étiquette, Apple ne lit pas le H.265
    if voulu == "origine" and not incrustation and codec_source in media.COPIABLES[cible]:
        essais.append(["-c:v", "copy", *(apple if codec_source == "hevc" else [])])
    codec = voulu if voulu in media.CODECS[cible] else media.CODECS[cible][0]
    for encodeurs in ([media.CARTE] if reglages["video_carte"] else []) + [media.PROCESSEUR]:
        if codec in encodeurs:
            options, niveaux = encodeurs[codec]
            essais.append([*options, str(niveaux[reglages["video_qualite"]]),
                           *(["-pix_fmt", "yuv420p"] if cible in ("mp4", "mov") else []), *(apple if codec == "h265" else [])])
    return essais
