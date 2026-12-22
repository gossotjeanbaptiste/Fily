import subprocess
from pathlib import Path

import conversion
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
    if incrustation:   # sous-titre dessiné dans l'image, avant le reste des filtres (GIF)
        if "-vf" in options:
            options[options.index("-vf") + 1] = f"{incrustation},{options[options.index('-vf') + 1]}"
        else:
            options += ["-vf", incrustation]
    video = choix.get("video") if choix.get("video") is not None else media._meilleure(liste, "video")
    piste = next((p for p in liste if p["index"] == video), {})
    codec = piste.get("codec")
    if codec == "h264" and cible in ("mp4", "mov") and piste["pixels"] not in ("yuv420p", "yuvj420p"):
        codec = None   # H.264 en 10 bits ou 4:4:4 : presque aucun appareil ne le lit, on le réencode au lieu de le copier
    for essai in media._essais(codec, cible, parametres.lire_parametres(), incrustation):
        # lancé dans le dossier du fichier : le filtre d'incrustation le désigne par son seul nom
        cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name,
               *carte, *essai, *options, *(["-threads", str(n)] if (n := parametres.coeurs()) else []), str(Path(sortie).resolve())]
        # stderr jeté : un tuyau non lu bloquerait ffmpeg une fois plein
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace",
                              creationflags=media.SANS_FENETRE | parametres.priorite(), cwd=source.parent) as proc:
            parametres.brider(proc)   # plafond de la jauge Ménager le PC
            try:
                for ligne in proc.stdout:  # lignes « out_time_us=12345678 » envoyées par -progress
                    if total and ligne.startswith("out_time_us=") and ligne[12:].strip().isdigit():
                        progression(min(int(ligne[12:]) / 1e6 / total, 1.0))
            except BaseException:   # progression interrompue (fichier retiré de la liste) : ffmpeg s'arrête aussi
                proc.kill()
                raise
        if proc.returncode == 0:
            break
    else:
        sortie.unlink(missing_ok=True)
        raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
    progression(1.0)
