import json
import subprocess

import conversion
import parametres
from conversion import media, unreal


def lancer_outil(arguments):
    """Lance fily-unreal.exe et renvoie sa dernière ligne JSON : {"type", "fichiers"} ou {"erreur"}."""
    exe = unreal.fily_unreal_exe()
    if exe is None:
        raise conversion.ErreurConversion("La partie Unreal n'est pas installée : relancez l'installeur de Fily et cochez-la.")
    try:
        fini = subprocess.run([str(exe), *arguments], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=600,
                              creationflags=media.SANS_FENETRE | parametres.priorite())
    except subprocess.TimeoutExpired as e:
        raise conversion.ErreurConversion("L'asset Unreal a pris trop de temps à convertir.") from e
    lignes = [ligne for ligne in fini.stdout.splitlines() if ligne.startswith("{")]
    if not lignes:
        raise conversion.ErreurConversion("fily-unreal n'a rien répondu.")
    return json.loads(lignes[-1])
