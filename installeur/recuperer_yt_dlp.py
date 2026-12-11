"""Télécharge yt-dlp.exe (dernière version officielle) dans outils/, après vérification de son SHA-256.

    python installeur/recuperer_yt_dlp.py

Lancé par publier.yml avant PyInstaller ; outils/yt-dlp.exe n'est pas versionné.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
DOSSIER = Path(__file__).resolve().parent.parent / "outils"


def lire(nom):
    with urllib.request.urlopen(BASE + nom, timeout=60) as r:
        return r.read()


def main():
    sommes = dict(reversed(l.split(maxsplit=1)) for l in lire("SHA2-256SUMS").decode().splitlines() if l.strip())
    exe = lire("yt-dlp.exe")
    if hashlib.sha256(exe).hexdigest() != sommes.get("yt-dlp.exe"):
        sys.exit("yt-dlp.exe : empreinte SHA-256 incorrecte, fichier refusé.")
    DOSSIER.mkdir(exist_ok=True)
    (DOSSIER / "yt-dlp.exe").write_bytes(exe)
    print(f"yt-dlp.exe : {len(exe) / 1e6:.1f} Mo, empreinte vérifiée.")


if __name__ == "__main__":
    main()
