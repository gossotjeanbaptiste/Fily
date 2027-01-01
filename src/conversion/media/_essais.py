from conversion import media


def _essais(codec_source, cible, reglages, incrustation=None, pochette=None):
    """Options vidéo à essayer l'une après l'autre, selon les Paramètres : la copie sans réencodage si elle est voulue
    et possible, puis chaque carte graphique si elle est choisie, et toujours le processeur en dernier recours.
    Pour un son : avec la pochette de l'album (pochette : index de son image), puis sans, si la sortie la refuse.
    [[]] pour une sortie dont l'image ne se règle pas (GIF, AVI)."""
    if pochette is not None and cible in media.AVEC_POCHETTE:
        return [["-map", f"0:{pochette}", "-c:v", "copy", "-disposition:v", "attached_pic"], []]
    if cible not in media.CODECS:
        return [[]]
    voulu, essais = reglages["video_codec"], []
    apple = ["-tag:v", "hvc1"] if cible in ("mp4", "mov") else []   # sans cette étiquette, Apple ne lit pas le H.265
    if voulu == "origine" and not incrustation and codec_source in media.COPIABLES[cible]:
        essais.append(["-c:v", "copy", *(apple if codec_source == "hevc" else [])])
    codec = voulu if voulu in media.CODECS[cible] else media.CODECS[cible][0]
    for encodeurs in (media.CARTES if reglages["video_carte"] else []) + [media.PROCESSEUR]:
        if encodeurs is media.WINDOWS and cible == "mkv":
            continue   # il ne donne ses en-têtes qu'avec la première image : le MKV les veut avant et échoue
        if codec in encodeurs:
            options, niveaux = encodeurs[codec]
            essais.append([*(o.format(niveaux[reglages["video_qualite"]]) for o in options),
                           *(["-pix_fmt", "yuv420p"] if cible in ("mp4", "mov") and "-pix_fmt" not in options else []), *(apple if codec == "h265" else [])])
    return essais
