import re
from pathlib import Path

import conversion
import formats
import parametres
from conversion import media


def convertir_media(source, sortie, cible, progression, pistes=None, coupe=None, filtre=None):
    """pistes : {video, audio: [...], sous_titres: [...], incruster} (index des flux) ; None : choix par défaut.
    coupe : (début, fin) en secondes du seul passage à garder ; l'image est alors toujours réencodée.
    filtre : filtre ffmpeg de plus sur l'image, réencodée elle aussi."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de convertir l'audio ou la vidéo.")
    entete = media._entete(exe, source)   # une seule lecture pour la durée et les pistes
    total = media.duree(exe, source, entete)
    liste = media.pistes(exe, source, entete)
    choix = pistes or media._defaut(liste, cible)
    saut, arret = [], []
    if coupe:
        total = coupe[1] - coupe[0]
        saut, arret = ["-ss", f"{coupe[0]:.3f}"], ["-t", f"{total:.3f}"]
    carte, incrustation = media._carte(liste, choix, cible, source.name)
    incrustation = ",".join(f for f in (filtre, incrustation) if f) or None
    options = list(media.ARGUMENTS[cible])
    filtres = [incrustation] if incrustation else []   # sous-titre dessiné dans l'image, avant les autres filtres
    if cible in ("mp4", "mov", "mkv"):
        filtres.append(media.TAILLE_PAIRE)
    if "-vf" in options:   # GIF
        i = options.index("-vf")
        filtres.append(options[i + 1])
        del options[i:i + 2]
    if cible in formats.SORTIES["audio"] and "Input #0, ogg" in entete:
        # un Ogg range titre, artiste et album avec la piste : à recopier pour tout le fichier, sinon ils se perdent
        options += ["-map_metadata", "0", "-map_metadata", "0:s:a"]
    pochette = re.search(r"Stream #0:(\d+).*\(attached pic\)", entete)
    video = choix.get("video") if choix.get("video") is not None else media._meilleure(liste, "video")
    piste = next((p for p in liste if p["index"] == video), {})
    codec = None if coupe else piste.get("codec")   # sans codec connu, jamais de copie : elle ne commence qu'à une image complète
    if codec == "h264" and cible in ("mp4", "mov") and piste["pixels"] not in ("yuv420p", "yuvj420p"):
        codec = None   # H.264 en 10 bits ou 4:4:4 : presque aucun appareil ne le lit, on le réencode au lieu de le copier
    for essai in media._essais(codec, cible, parametres.lire_parametres(), incrustation, pochette and pochette[1]):
        if filtres and "copy" not in essai:   # une image copiée sans réencodage ne se filtre pas
            essai = [*essai, "-vf", ",".join(filtres)]
        # lancé dans le dossier du fichier : le filtre d'incrustation le désigne par son seul nom
        cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", *saut, "-i", source.name, *arret,
               *carte, *essai, *options, *(["-threads", str(n)] if (n := parametres.coeurs()) else []), str(Path(sortie).resolve())]
        detail = media._lancer(cmd, source, total, progression)
        if not detail:
            break
    else:
        sortie.unlink(missing_ok=True)
        raise media._echec(detail)
    progression(1.0)
