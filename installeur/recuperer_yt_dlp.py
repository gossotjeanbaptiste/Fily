"""Télécharge yt-dlp.exe dans outils/, dernière version officielle (les sites changent souvent), après vérification de
son SHA-256. Son moteur JavaScript, Deno, est récupéré par Fily au premier lien (src/telechargement/deno_exe.py).

    python installeur/recuperer_yt_dlp.py

Lancé par publier.yml avant PyInstaller ; yt-dlp.exe n'est pas versionné.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
DOSSIER = Path(__file__).resolve().parent.parent / "outils"


def lire(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def verifier(nom, contenu, empreinte):
    if hashlib.sha256(contenu).hexdigest() != empreinte:
        sys.exit(f"{nom} : empreinte SHA-256 incorrecte, fichier refusé.")
    return contenu


def poser(nom, contenu):
    DOSSIER.mkdir(exist_ok=True)
    (DOSSIER / nom).write_bytes(contenu)
    print(f"{nom} : {len(contenu) / 1e6:.1f} Mo, empreinte vérifiée.")


def main():
    sommes = dict(reversed(l.split(maxsplit=1)) for l in lire(BASE + "SHA2-256SUMS").decode().splitlines() if l.strip())
    poser("yt-dlp.exe", verifier("yt-dlp.exe", lire(BASE + "yt-dlp.exe"), sommes.get("yt-dlp.exe")))


if __name__ == "__main__":
    main()
