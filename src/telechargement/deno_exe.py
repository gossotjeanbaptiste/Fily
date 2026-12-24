import os
import shutil
import threading
import time
import zipfile

import mise_a_jour
import telechargement

VERROU = threading.Lock()   # deux liens analysés en même temps : un seul téléchargement
ECHEC = None                # instant du dernier échec


def deno_exe():
    """deno.exe rangé dans %LOCALAPPDATA%\\Fily, récupéré au premier lien : l'installeur pèse 35 Mo de moins.
    None s'il ne peut pas l'être : nouvel essai dix minutes plus tard, pas à chaque lien d'une playlist."""
    global ECHEC
    exe = telechargement.DENO_EXE
    with VERROU:
        if exe.exists():
            return exe
        if ECHEC is not None and time.monotonic() - ECHEC < 600:
            return None
        archive, tmp = exe.with_suffix(".zip"), exe.with_suffix(".tmp")
        try:
            exe.parent.mkdir(parents=True, exist_ok=True)
            mise_a_jour._telecharger(telechargement.DENO, archive, timeout=15)
            if mise_a_jour.empreinte(archive) != telechargement.DENO_SHA256:
                raise ValueError("empreinte SHA-256 différente : fichier corrompu ou modifié")
            with zipfile.ZipFile(archive) as z, z.open("deno.exe") as source, open(tmp, "wb") as f:
                shutil.copyfileobj(source, f)
            os.replace(tmp, exe)   # jamais d'exe à moitié écrit
            return exe
        except Exception:   # pas d'Internet, disque plein, fichier refusé : yt-dlp fera sans
            ECHEC = time.monotonic()
            return None
        finally:
            for reste in (archive, tmp):
                try:
                    reste.unlink(missing_ok=True)
                except OSError:   # encore tenu par l'antivirus : écrasé au prochain essai
                    pass
