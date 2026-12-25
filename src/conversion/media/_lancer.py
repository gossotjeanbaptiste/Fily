import logging
import subprocess
import tempfile

import parametres
from conversion import media


def _lancer(cmd, source, total, progression):
    """Lance ffmpeg (avec -progress pipe:1) dans le dossier de source et suit son avancement ; total : durée en secondes, None
    si inconnue. Renvoie None s'il a réussi, sinon le début de ses erreurs."""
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
        return None
    logging.getLogger("fily").warning("ffmpeg vers %s : %s", cmd[-1], detail)
    return detail or "erreur sans détail"
