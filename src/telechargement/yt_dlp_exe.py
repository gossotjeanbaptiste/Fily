import os
import shutil
import sys
from pathlib import Path

import telechargement


def yt_dlp_exe():
    """yt-dlp.exe copié dans %LOCALAPPDATA%\\Fily (dossier inscriptible : « yt-dlp -U » peut le remplacer, et le .msi
    ne l'écrase pas). La copie vient de l'exe embarqué, ou de outils/ depuis le code. None si introuvable."""
    local = telechargement.DOSSIER / "yt-dlp.exe"
    if not local.exists():
        embarque = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2] / "outils")) / "yt-dlp.exe"
        if not embarque.exists():
            return None
        local.parent.mkdir(parents=True, exist_ok=True)
        tmp = local.with_suffix(".tmp")
        shutil.copyfile(embarque, tmp)
        os.replace(tmp, local)  # jamais d'exe à moitié copié
    return local
