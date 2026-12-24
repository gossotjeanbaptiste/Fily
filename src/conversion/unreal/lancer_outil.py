import json
import subprocess
import time

import conversion
import parametres
from conversion import media, unreal


def lancer_outil(arguments, progression=lambda fraction: None):
    """Lance fily-unreal.exe et renvoie sa dernière ligne JSON : {"type", "fichiers"} ou {"erreur"}.
    progression est appelée pendant l'attente : si elle lève une erreur (fichier retiré, Fily fermé), l'outil est arrêté."""
    exe = unreal.fily_unreal_exe()
    if exe is None:
        raise conversion.ErreurConversion("La partie Unreal n'est pas installée : relancez l'installeur de Fily et cochez-la.")
    debut = time.monotonic()
    with subprocess.Popen([str(exe), *arguments], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                          errors="replace", creationflags=media.SANS_FENETRE | parametres.priorite()) as proc:
        try:
            texte = None
            while texte is None:
                try:
                    texte = proc.communicate(timeout=0.3)[0]
                except subprocess.TimeoutExpired:
                    progression(None)
                    if time.monotonic() - debut > unreal.LIMITE:
                        raise conversion.ErreurConversion("L'asset Unreal a pris trop de temps à convertir.") from None
        except BaseException:
            proc.kill()
            raise
    lignes = [ligne for ligne in texte.splitlines() if ligne.startswith("{")]
    if not lignes:
        raise conversion.ErreurConversion("fily-unreal n'a rien répondu.")
    return json.loads(lignes[-1])
