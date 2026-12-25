import logging
import re
import subprocess
import tempfile
from pathlib import Path

import conversion
import formats
import parametres
from conversion import media


def convertir_media(source, sortie, cible, progression, pistes=None):
    """pistes : {video, audio: [...], sous_titres: [...], incruster} (index des flux) ; None : choix par défaut."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de convertir l'audio ou la vidéo.")
    entete = media._entete(exe, source)   # une seule lecture pour la durée et les pistes
    total = media.duree(exe, source, entete)
    liste = media.pistes(exe, source, entete)
    choix = pistes or media._defaut(liste, cible)
    carte, incrustation = media._carte(liste, choix, cible, source.name)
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
    codec = piste.get("codec")
    if codec == "h264" and cible in ("mp4", "mov") and piste["pixels"] not in ("yuv420p", "yuvj420p"):
        codec = None   # H.264 en 10 bits ou 4:4:4 : presque aucun appareil ne le lit, on le réencode au lieu de le copier
    for essai in media._essais(codec, cible, parametres.lire_parametres(), incrustation, pochette and pochette[1]):
        if filtres and "copy" not in essai:   # une image copiée sans réencodage ne se filtre pas
            essai = [*essai, "-vf", ",".join(filtres)]
        # lancé dans le dossier du fichier : le filtre d'incrustation le désigne par son seul nom
        cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name,
               *carte, *essai, *options, *(["-threads", str(n)] if (n := parametres.coeurs()) else []), str(Path(sortie).resolve())]
        # stderr dans un fichier : un tuyau non lu bloquerait ffmpeg une fois plein
        with tempfile.TemporaryFile() as erreurs, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=erreurs, text=True, errors="replace",
                              creationflags=media.SANS_FENETRE | parametres.priorite(), cwd=source.parent) as proc:
            parametres.brider(proc)   # plafond de la jauge Ménager le PC
            try:
                for ligne in proc.stdout:  # lignes « out_time_us=12345678 » envoyées par -progress
                    if total and ligne.startswith("out_time_us=") and ligne[12:].strip().isdigit():
                        progression(min(int(ligne[12:]) / 1e6 / total, 1.0))
                    elif not total:   # durée inconnue (vidéo enregistrée par un navigateur) : pas de pourcentage, mais la croix arrête
                        progression(None)
            except BaseException:   # progression interrompue (fichier retiré de la liste) : ffmpeg s'arrête aussi
                proc.kill()
                raise
            proc.wait()
            erreurs.seek(0)
            detail = erreurs.read(4000).decode("utf-8", errors="replace").strip()   # le début : la première erreur explique les autres
        if proc.returncode == 0:
            break
        logging.getLogger("fily").warning("ffmpeg vers %s : %s", cible, detail)
    else:
        sortie.unlink(missing_ok=True)
        if "No space left" in detail:
            raise conversion.ErreurConversion(conversion.DISQUE_PLEIN)
        raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
    progression(1.0)
