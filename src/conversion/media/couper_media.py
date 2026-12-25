import conversion
import formats
from conversion import media


def couper_media(source, dossier, progression, debut, fin, precis):
    """Garde le passage de debut à fin (secondes). Un son est coupé sans être réencodé. Une vidéo aussi si precis est faux,
    mais elle commence alors à l'image complète d'avant, jusqu'à quelques secondes plus tôt ; sinon elle est réencodée.
    Renvoie le chemin produit, au format d'origine (MP4 si Fily ne sait pas écrire ce format)."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de couper ce fichier.")
    ext = formats.extension(source.name)
    entete = media._entete(exe, source)
    pistes = media.pistes(exe, source, entete)
    video = media._meilleure(pistes, "video") is not None
    if video and precis:
        cible = ext if ext in formats.SORTIES["video"] else "mp4"
        choix = media._defaut(pistes, cible)
        if media._possible(pistes, cible)["audio_max"] is None:   # toutes les langues, celle par défaut en premier
            choix["audio"] += [p["index"] for p in pistes if p["genre"] == "audio" and p["index"] not in choix["audio"]]
        sortie = dossier / f"coupe.{cible}"
        media.convertir_media(source, sortie, cible, progression, choix, (debut, fin))
        return sortie
    sortie = dossier / f"coupe.{ext}"

    def ffmpeg(*options, vers=sortie):
        detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", *options, str(vers.resolve())],
                               source, fin - debut, progression)
        if detail:
            vers.unlink(missing_ok=True)
            raise media._echec(detail)
        return vers

    depart, passage = ["-ss", f"{debut:.3f}"], ["-t", f"{fin - debut:.3f}", "-avoid_negative_ts", "make_zero"]
    # -ss avant -i saute directement au bon endroit ; après, il lit tout depuis le début : juste pour un son, dont la position
    # ne serait sinon qu'estimée (AAC, MP3)
    if video:
        return ffmpeg(*depart, "-i", source.name, *passage, "-map", "0:v", "-map", "0:a?", "-map", "0:s?", "-c", "copy")
    # un FLAC copié garderait la durée et les repères de l'original ; le réécrire ne perd rien
    ffmpeg("-i", source.name, *depart, *passage, "-map", "0:a", "-c", "flac" if ext == "flac" else "copy")
    if "(attached pic)" in entete and ext in media.AVEC_POCHETTE:   # à l'instant zéro, la pochette est coupée : remise ensuite
        return ffmpeg("-i", str(sortie.resolve()), "-i", source.name, "-map", "0:a", "-map", "1:v", "-c", "copy", "-disposition:v", "attached_pic",
                      *(["-id3v2_version", "3"] if ext == "mp3" else []), vers=dossier / f"coupe-pochette.{ext}")
    return sortie
