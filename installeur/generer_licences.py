"""Régénère licences/ : le texte des licences de tout ce que Fily embarque.
À relancer quand une dépendance change (python installeur/generer_licences.py), puis commiter licences/.
Lit les paquets Python installés et les paquets NuGet de outils-unreal ; télécharge les textes absents du PC."""
import importlib.metadata as meta
import re
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "licences"
PYTHON = ["flask", "pillow", "pillow-heif", "openpyxl", "imageio-ffmpeg", "markdown", "xhtml2pdf", "python-docx"]
NUGET = Path.home() / ".nuget" / "packages"
DOTNET = Path(r"C:\Program Files\dotnet")
TEXTES = {   # textes qui ne sont pas sur le PC
    "programmes/ffmpeg-GPL-3.0.txt": "https://raw.githubusercontent.com/spdx/license-list-data/main/text/GPL-3.0-or-later.txt",
    "programmes/yt-dlp-LICENSE.txt": "https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/LICENSE",
    "programmes/yt-dlp-THIRD_PARTY_LICENSES.txt": "https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/THIRD_PARTY_LICENSES.txt",
    "fily-unreal/CUE4Parse-LICENSE.txt": "https://raw.githubusercontent.com/FabianFG/CUE4Parse/master/LICENSE",
    "fily-unreal/CUE4Parse-NOTICE.txt": "https://raw.githubusercontent.com/FabianFG/CUE4Parse/master/NOTICE",
    "polices/Geist-OFL.txt": "https://raw.githubusercontent.com/vercel/geist-font/main/OFL.txt",
}
NOMS_LICENCE = re.compile(r"(licen[cs]e|copying|notice|authors)", re.I)


def _cle(nom):
    return re.sub(r"[-_.]+", "-", nom).lower()


def _paquets_python():
    """Dépendances de Fily, avec celles de leurs dépendances (hors extras)."""
    vus, todo = {}, list(PYTHON)
    while todo:
        nom = todo.pop()
        if _cle(nom) in vus:
            continue
        try:
            dist = meta.distribution(nom)
        except meta.PackageNotFoundError:
            continue
        vus[_cle(nom)] = dist
        todo += [re.split(r"[ ;<>=!~\[(]", r)[0] for r in dist.requires or [] if "extra ==" not in r]
    return sorted(vus.values(), key=lambda d: d.metadata["Name"].lower())


def _python(lignes):
    for dist in _paquets_python():
        nom, version = dist.metadata["Name"], dist.version
        licence = dist.metadata.get("License-Expression") or (dist.metadata.get("License") or "").split("\n")[0][:60]
        fichiers = [f for f in dist.files or [] if NOMS_LICENCE.search(f.name) and f.suffix not in (".py", ".pyc")]
        textes = [f"===== {f} =====\n{Path(f.locate()).read_text(encoding='utf-8', errors='replace')}" for f in fichiers
              if Path(f.locate()).is_file()]
        if not textes:
            textes = [f"Licence : {licence or 'voir le projet'}\nProjet : {dist.metadata.get('Home-page') or ''}"]
        (SORTIE / "python" / f"{nom}-{version}.txt").write_text("\n\n".join(textes), encoding="utf-8")
        lignes.append(f"| {nom} | {version} | {licence or 'voir le fichier'} | `python/{nom}-{version}.txt` |")
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", SORTIE / "python" / "Python.txt")
    lignes.append(f"| Python | {sys.version.split()[0]} | PSF-2.0 | `python/Python.txt` |")


def _nuget(lignes):
    sortie = subprocess.run(["dotnet", "list", str(RACINE / "outils-unreal"), "package", "--include-transitive"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    blocs = []
    for nom, version in re.findall(r">\s+(\S+)\s+(?:\S+\s+)?(\d[\w.\-]*)\s*$", sortie, re.M):
        dossier = NUGET / nom.lower() / version
        nuspec = next(dossier.glob("*.nuspec"), None)
        if nuspec is None or "macOS" in nom or nom.startswith("Microsoft.NET.ILLink"):
            continue   # non embarqué dans l'exe Windows
        racine = ET.parse(nuspec).getroot()
        champ = lambda balise: next((e.text or "" for e in racine.iter() if e.tag.endswith(balise)), "")
        licence = champ("}license") or champ("licenseUrl")
        textes = [f.read_text(encoding="utf-8", errors="replace") for f in dossier.rglob("*")
                  if f.is_file() and NOMS_LICENCE.search(f.stem) and f.suffix.lower() in (".txt", ".md", "")]
        blocs.append(f"===== {nom} {version} =====\nLicence : {licence}\nCopyright : {champ('}copyright')}\n"
                     f"Projet : {champ('}projectUrl')}\n" + "\n".join(textes))
        lignes.append(f"| {nom} | {version} | {licence or 'voir le fichier'} | `fily-unreal/paquets-nuget.txt` |")
    (SORTIE / "fily-unreal" / "paquets-nuget.txt").write_text("\n\n".join(blocs), encoding="utf-8")
    for nom in ("LICENSE.txt", "ThirdPartyNotices.txt"):
        shutil.copyfile(DOTNET / nom, SORTIE / "fily-unreal" / f"dotnet-{nom}")
    lignes.append("| Runtime .NET | 10 | MIT | `fily-unreal/dotnet-LICENSE.txt`, `dotnet-ThirdPartyNotices.txt` |")


def main():
    shutil.rmtree(SORTIE, ignore_errors=True)
    for sous in ("python", "programmes", "fily-unreal", "polices"):
        (SORTIE / sous).mkdir(parents=True)
    for chemin, url in TEXTES.items():
        with urllib.request.urlopen(url, timeout=30) as r:
            (SORTIE / chemin).write_bytes(r.read())
    import imageio_ffmpeg
    version_ffmpeg = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-version"], capture_output=True, text=True).stdout
    (SORTIE / "programmes" / "ffmpeg-LISEZMOI.txt").write_text(
        "ffmpeg est embarqué par imageio-ffmpeg, comme programme à part (ffmpeg-win-x86_64-*.exe).\n"
        "Cette version est compilée avec --enable-gpl --enable-version3 : elle est sous licence GPL 3 (ffmpeg-GPL-3.0.txt).\n"
        "Code source : https://ffmpeg.org/download.html ; compilation utilisée : https://www.gyan.dev/ffmpeg/builds/ ;\n"
        "paquet : https://github.com/imageio/imageio-ffmpeg\n\n" + version_ffmpeg, encoding="utf-8")
    lignes = []
    _python(lignes)
    _nuget(lignes)
    (SORTIE / "LISEZMOI.md").write_text(f"""# Licences des composants de Fily

Fily embarque les programmes et bibliothèques ci-dessous. Chacun garde sa licence ; le texte complet est dans ce dossier.
Fichier généré par `python installeur/generer_licences.py`.

## Programmes à part

| Composant | Licence | Fichiers |
|-----------|---------|----------|
| ffmpeg (audio et vidéo) | GPL 3 | `programmes/ffmpeg-GPL-3.0.txt`, `programmes/ffmpeg-LISEZMOI.txt` (code source) |
| yt-dlp (page Télécharger une vidéo) | Unlicense, et les licences de ce qu'il embarque | `programmes/yt-dlp-LICENSE.txt`, `programmes/yt-dlp-THIRD_PARTY_LICENSES.txt` |
| fily-unreal (page Unreal), avec CUE4Parse | Apache 2.0 | `fily-unreal/CUE4Parse-LICENSE.txt`, `fily-unreal/CUE4Parse-NOTICE.txt` |

## Police

| Composant | Licence | Fichier |
|-----------|---------|---------|
| Geist | SIL Open Font License 1.1 | `polices/Geist-OFL.txt` |

## Bibliothèques

| Composant | Version | Licence | Fichier |
|-----------|---------|---------|---------|
{chr(10).join(lignes)}
""", encoding="utf-8")
    print(f"{len(lignes)} composants dans {SORTIE}")


if __name__ == "__main__":
    main()
