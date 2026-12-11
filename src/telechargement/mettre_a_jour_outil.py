import datetime
import subprocess
import threading

import telechargement
from conversion import media


def mettre_a_jour_outil():
    """« yt-dlp -U » en arrière-plan, au plus une fois par jour : les sites changent souvent, yt-dlp suit.
    Un échec (pas d'Internet, pas d'exe) n'empêche rien."""
    try:
        marque, jour = telechargement.DOSSIER / "yt-dlp-maj.txt", datetime.date.today().isoformat()
        if marque.exists() and marque.read_text() == jour:
            return
        exe = telechargement.yt_dlp_exe()
        if not exe:
            return
        marque.write_text(jour)
        threading.Thread(target=subprocess.run, args=([str(exe), "-U"],), daemon=True,
                         kwargs=dict(capture_output=True, timeout=300, creationflags=media.SANS_FENETRE)).start()
    except Exception:
        pass
