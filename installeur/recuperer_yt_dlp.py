"""Télécharge dans outils/, après vérification de leur SHA-256 :
- yt-dlp.exe, dernière version officielle (les sites changent souvent) ;
- qjs.exe (QuickJS-NG), le moteur JavaScript dont yt-dlp a besoin pour YouTube, version et empreinte fixées ici.

    python installeur/recuperer_yt_dlp.py

Lancé par publier.yml avant PyInstaller ; ces deux programmes ne sont pas versionnés.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
# pour changer de version : adresse, empreinte publiée par GitHub sur la page de la version, et licences/
QJS = "https://github.com/quickjs-ng/quickjs/releases/download/v0.18.0/qjs-windows-x86_64.exe"
QJS_SHA256 = "ff03398d74ea6e6bd3a8e58058f7003225abcac229d7d57775b7aaae812a49c7"
DOSSIER = Path(__file__).resolve().parent.parent / "outils"


def lire(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


def poser(nom, contenu, empreinte):
    if hashlib.sha256(contenu).hexdigest() != empreinte:
        sys.exit(f"{nom} : empreinte SHA-256 incorrecte, fichier refusé.")
    DOSSIER.mkdir(exist_ok=True)
    (DOSSIER / nom).write_bytes(contenu)
    print(f"{nom} : {len(contenu) / 1e6:.1f} Mo, empreinte vérifiée.")


def main():
    sommes = dict(reversed(l.split(maxsplit=1)) for l in lire(BASE + "SHA2-256SUMS").decode().splitlines() if l.strip())
    poser("yt-dlp.exe", lire(BASE + "yt-dlp.exe"), sommes.get("yt-dlp.exe"))
    poser("qjs.exe", lire(QJS), QJS_SHA256)


if __name__ == "__main__":
    main()
