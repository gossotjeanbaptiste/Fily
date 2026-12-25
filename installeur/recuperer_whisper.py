"""Télécharge whisper.cpp (sous-titres automatiques) dans outils/whisper/, version figée, après vérification de son SHA-256.
Son modèle est récupéré par Fily au premier usage (src/conversion/transcription/).

    python installeur/recuperer_whisper.py

Lancé par publier.yml avant PyInstaller ; outils/whisper n'est pas versionné.
"""
import io
import re
import shutil
import zipfile
from pathlib import Path

from recuperer_yt_dlp import DOSSIER, lire, verifier

URL = "https://github.com/ggml-org/whisper.cpp/releases/download/v1.9.2/whisper-bin-x64.zip"
SHA256 = "49dcc16de826f20bd53d44f947a1ae49dfa81f86cad67a64d80820cb192d674a"
UTILES = re.compile(r"Release/(whisper-cli\.exe|whisper\.dll|ggml(-base|-cpu-\w+)?\.dll)")   # le reste : essais, micro, serveur
# bibliothèques de Visual C++ : absentes d'un Windows neuf, présentes sur le PC qui fabrique l'installeur
VISUAL_C = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll", "vcomp140.dll")


def main():
    dossier = DOSSIER / "whisper"
    shutil.rmtree(dossier, ignore_errors=True)
    dossier.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(verifier("whisper-bin-x64.zip", lire(URL), SHA256))) as archive:
        for nom in filter(UTILES.fullmatch, archive.namelist()):
            (dossier / Path(nom).name).write_bytes(archive.read(nom))
    for nom in VISUAL_C:
        shutil.copyfile(Path(r"C:\Windows\System32") / nom, dossier / nom)
    fichiers = list(dossier.iterdir())
    print(f"whisper.cpp : {len(fichiers)} fichiers, {sum(f.stat().st_size for f in fichiers) / 1e6:.1f} Mo, empreinte vérifiée.")


if __name__ == "__main__":
    main()
