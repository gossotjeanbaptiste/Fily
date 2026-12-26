from conversion import media


def _filtre_clip(taille, ips, forme, tour, place):
    """Filtres ffmpeg qui amènent l'image d'une vidéo à la taille et au rythme communs : tournée (tour, en degrés à droite), puis
    recadrée aux proportions forme (place : partie gardée, de 0 à 1), ou entière avec des bandes noires si forme est None."""
    largeur, hauteur = taille
    filtres = [*media.TOURS[tour], "scale=trunc(iw*sar/2)*2:trunc(ih/2)*2", "setsar=1"]
    if forme:
        filtres += [f"crop=min(iw\\,ih*{forme:.6f}):min(ih\\,iw/{forme:.6f}):(iw-ow)*{place:.4f}:(ih-oh)*{place:.4f}", f"scale={largeur}:{hauteur}"]
    else:
        filtres += [f"scale={largeur}:{hauteur}:force_original_aspect_ratio=decrease:force_divisible_by=2", f"pad={largeur}:{hauteur}:(ow-iw)/2:(oh-ih)/2"]
    return ",".join([*filtres, "setsar=1", f"fps={ips:g}", "format=yuv420p", "setpts=PTS-STARTPTS"])
