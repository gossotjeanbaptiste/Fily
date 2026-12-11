import subprocess

import conversion
import parametres
from conversion import media


def convertir_media(source, sortie, cible, progression):
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de convertir l'audio ou la vidéo.")
    total = media.duree(exe, source)
    cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", str(source),
           *media.ARGUMENTS[cible], *(["-threads", str(n)] if (n := parametres.coeurs()) else []), str(sortie)]
    # stderr jeté : un tuyau non lu bloquerait ffmpeg une fois plein
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace",
                          creationflags=media.SANS_FENETRE | parametres.priorite()) as proc:
        parametres.brider(proc)   # plafond de la jauge Ménager le PC
        for ligne in proc.stdout:  # lignes « out_time_us=12345678 » envoyées par -progress
            if total and ligne.startswith("out_time_us=") and ligne[12:].strip().isdigit():
                progression(min(int(ligne[12:]) / 1e6 / total, 1.0))
    if proc.returncode != 0:
        sortie.unlink(missing_ok=True)
        raise conversion.ErreurConversion("Fichier audio/vidéo illisible ou endommagé.")
    progression(1.0)
