import collections
import subprocess

import conversion
import parametres
import telechargement
from conversion import media


def telecharger(url, cible, hauteur, fps, dossier, progression):
    """Télécharge le lien dans dossier/media.<cible> et renvoie ce chemin.
    hauteur, fps : qualité vidéo et images par seconde maximales voulues (1080, 60…), None pour la meilleure.
    progression(None) : étape sans
    pourcentage (assemblage de l'image et du son, extraction du son)."""
    exe = telechargement.yt_dlp_exe()
    if not exe:
        raise conversion.ErreurConversion("yt-dlp est introuvable : réinstallez Fily.")
    if cible in telechargement.AUDIO:
        choix = ["-f", "ba/b", "-x", "--audio-format", cible]
    else:
        # « ? » : garde aussi les flux dont la hauteur ou les images par seconde sont inconnues
        h = (f"[height<=?{int(hauteur)}]" if hauteur else "") + (f"[fps<=?{int(fps)}]" if fps else "")
        choix = ["-f", f"bv*{h}+ba/b{h}", "--merge-output-format", cible]
        choix += ["-S", telechargement.TRI[cible]] if cible in telechargement.TRI else []
    ffmpeg = media.ffmpeg_exe()
    cmd = [str(exe), "--ignore-config", "--no-playlist", "--newline", "--progress-template", telechargement.PROGRESSION,
           *(["--ffmpeg-location", ffmpeg] if ffmpeg else []), *choix, "-o", str(dossier / "media.%(ext)s"),
           "--", url]  # « -- » : le lien ne peut pas être lu comme une option
    flux, n, dernieres = 1, -1, collections.deque(maxlen=30)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
                          creationflags=media.SANS_FENETRE | parametres.priorite()) as proc:
        parametres.brider(proc)   # plafond de la jauge Ménager le PC
        try:
            for ligne in proc.stdout:
                if ligne.startswith("fily "):  # « fily <octets reçus> <total> <total estimé> »
                    _, fait, total, estime = (ligne.split() + ["NA"] * 4)[:4]
                    taille = next((float(x) for x in (total, estime) if x.replace(".", "", 1).isdigit()), 0)
                    if taille and n >= 0 and fait.isdigit():
                        progression(min((n + min(int(fait) / taille, 1.0)) / flux, 1.0))
                    continue
                dernieres.append(ligne)
                if "format(s):" in ligne:  # « Downloading 1 format(s): 396+251 » : image et son téléchargés à part
                    flux = ligne.rsplit(":", 1)[1].count("+") + 1
                elif ligne.startswith("[download] Destination:"):
                    n += 1
                elif ligne.startswith(("[Merger]", "[ExtractAudio]", "[VideoRemuxer]", "[Fixup")):
                    progression(None)
        except BaseException:   # progression interrompue (lien retiré de la liste) : yt-dlp s'arrête aussi
            proc.kill()   # son second processus (yt-dlp.exe se relance) s'arrête avec lui
            raise
    sortie = dossier / f"media.{cible}"
    if proc.returncode != 0 or not sortie.exists():
        raise conversion.ErreurConversion(telechargement._message_erreur("".join(dernieres)))
    return sortie
