import collections
import json
import logging
import os
import re
import subprocess

import conversion
import parametres
from conversion import media, transcription


def _ecouter(exe, modele, son, langue, progression):
    """Lance whisper sur un WAV mono à 16 kHz. Renvoie (langue entendue, [{debut, fin, texte}]), temps en secondes."""
    dossier = son.parent.resolve()
    try:   # chemin relatif : whisper plante si celui du modèle contient un accent, comme un nom d'utilisateur Windows
        chemin = os.path.relpath(modele.resolve(), dossier)
    except ValueError:   # un autre disque
        chemin = str(modele)
    # -mc 0 : chaque passage est écouté sans se fier au précédent, une erreur ne se répète pas en boucle
    cmd = [str(exe), "-m", chemin, "-f", son.name, "-l", langue, "-t", str(parametres.coeurs() or min(8, os.cpu_count() or 4)),
           "-mc", "0", "-sns", "-ml", str(transcription.CARACTERES), "-sow", "-oj", "-of", "ecoute", "-pp"]
    fin = collections.deque(maxlen=20)
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", creationflags=media.SANS_FENETRE | parametres.priorite(), cwd=dossier) as proc:
        parametres.brider(proc)
        try:
            for ligne in proc.stdout:
                fin.append(ligne)
                m = re.search(r"progress =\s*(\d+)%", ligne)
                progression(int(m[1]) / 100 if m else None)
        except BaseException:   # retiré de la liste
            proc.kill()
            raise
    resultat = dossier / "ecoute.json"
    if proc.returncode or not resultat.exists():
        logging.getLogger("fily").warning("whisper (code %s) : %s", proc.returncode, "".join(fin))
        raise conversion.ErreurConversion("L'écoute s'est arrêtée. Fermez d'autres programmes pour libérer de la mémoire, puis réessayez, ou choisissez Rapide.")
    lu = json.loads(resultat.read_bytes().decode("utf-8", errors="replace"))
    resultat.unlink()
    lignes = [{"debut": p["offsets"]["from"] / 1000, "fin": p["offsets"]["to"] / 1000, "texte": " ".join(p["text"].split())} for p in lu["transcription"]]
    return lu["result"]["language"], [ligne for ligne in lignes if ligne["texte"] and ligne["fin"] > ligne["debut"]]
