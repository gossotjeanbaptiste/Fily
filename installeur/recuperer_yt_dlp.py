"""Télécharge dans outils/, après vérification de leur SHA-256 :
- yt-dlp.exe, dernière version officielle (les sites changent souvent) ;
- deno.exe, le moteur JavaScript dont yt-dlp a besoin pour YouTube, version et empreinte fixées ici
  (QuickJS, bien plus petit, a été écarté : environ 10 s de plus par lien).

    python installeur/recuperer_yt_dlp.py

Lancé par publier.yml avant PyInstaller ; ces deux programmes ne sont pas versionnés.
"""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
# pour changer de version : adresse, empreinte publiée par GitHub sur la page de la version, et licences/
DENO = "https://github.com/denoland/deno/releases/download/v2.9.9/deno-x86_64-pc-windows-msvc.zip"
DENO_SHA256 = "efdeb5d780faba02b4af2dddaaae6b360c188f97f0e43774df56e0240b7aeade"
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
    with zipfile.ZipFile(io.BytesIO(verifier("deno.zip", lire(DENO), DENO_SHA256))) as z:
        poser("deno.exe", z.read("deno.exe"))


if __name__ == "__main__":
    main()
