"""Régénère licences/ : le texte des licences de tout ce que Fily embarque.
À relancer quand une dépendance change (python installeur/generer_licences.py), puis commiter licences/.
Lit les paquets Python installés et les paquets NuGet de outils-unreal ; télécharge les textes absents du PC."""
import importlib.metadata as meta
import io
import json
import re
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "licences"
PYTHON = ["flask", "pillow", "pillow-heif", "openpyxl", "imageio-ffmpeg", "markdown", "xhtml2pdf", "python-docx", "pypdfium2", "pypdf", "resvg-py", "imagecodecs", "rawpy", "xlrd", "pyyaml", "py7zr", "olefile", "trimesh", "networkx", "pystray", "pywebview", "opencv-python-headless"]
NUGET = Path.home() / ".nuget" / "packages"
DOTNET = Path(r"C:\Program Files\dotnet")
TEXTES = {   # textes qui ne sont pas sur le PC
    "programmes/ffmpeg-GPL-3.0.txt": "https://raw.githubusercontent.com/spdx/license-list-data/main/text/GPL-3.0-or-later.txt",
    "programmes/yt-dlp-LICENSE.txt": "https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/LICENSE",
    "programmes/yt-dlp-THIRD_PARTY_LICENSES.txt": "https://raw.githubusercontent.com/yt-dlp/yt-dlp/master/THIRD_PARTY_LICENSES.txt",
    "programmes/deno-LICENSE.md": "https://raw.githubusercontent.com/denoland/deno/v2.9.9/LICENSE.md",
    "programmes/whisper.cpp-LICENSE.txt": "https://raw.githubusercontent.com/ggml-org/whisper.cpp/v1.9.2/LICENSE",
    "programmes/whisper-LICENSE.txt": "https://raw.githubusercontent.com/openai/whisper/main/LICENSE",
    "programmes/webview2-LICENSE.txt": "https://raw.githubusercontent.com/MicrosoftEdge/WebView2Samples/main/LICENSE",
    "programmes/isnet-LICENSE.md": "https://raw.githubusercontent.com/xuebinqin/DIS/main/LICENSE.md",
    "fily-unreal/CUE4Parse-LICENSE.txt": "https://raw.githubusercontent.com/FabianFG/CUE4Parse/master/LICENSE",
    "fily-unreal/CUE4Parse-NOTICE.txt": "https://raw.githubusercontent.com/FabianFG/CUE4Parse/master/NOTICE",
    "polices/Geist-OFL.txt": "https://raw.githubusercontent.com/vercel/geist-font/main/OFL.txt",
}
WEBVIEW2 = "1.0.3856.49"   # version des DLL livrées par pywebview (webview/lib) ; leur licence n'est que dans le paquet NuGet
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


def _projet(dist):
    """Adresse du projet d'un paquet Python (Home-page, sinon la première Project-URL utile)."""
    urls = dict(reversed([[x.strip() for x in u.split(",", 1)] for u in dist.metadata.get_all("Project-URL") or []]))
    for cle in ("Homepage", "homepage", "Home", "Source", "Source Code", "Repository", "Code", "Documentation"):
        if urls.get(cle):
            return urls[cle]
    return dist.metadata.get("Home-page") or next(iter(urls.values()), "")


def _licence_python(dist):
    """Licence courte d'un paquet Python : License-Expression, sinon License, sinon le classifieur « License :: »."""
    licence = dist.metadata.get("License-Expression") or (dist.metadata.get("License") or "").split("\n")[0]
    if not licence or len(licence) > 60:
        classes = [c.split("::")[-1].strip() for c in dist.metadata.get_all("Classifier") or [] if c.startswith("License ::")]
        licence = classes[0] if classes else licence
    return licence[:60]


def _webview2():
    url = f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{WEBVIEW2}/microsoft.web.webview2.{WEBVIEW2}.nupkg"
    with urllib.request.urlopen(url, timeout=60) as r, zipfile.ZipFile(io.BytesIO(r.read())) as z:
        (SORTIE / "programmes" / "webview2-LICENSE.txt").write_bytes(z.read("LICENSE.txt"))


def _python(composants):
    for dist in _paquets_python():
        nom, version = dist.metadata["Name"], dist.version
        licence = _licence_python(dist)
        fichiers = [f for f in dist.files or [] if any(NOMS_LICENCE.search(p) for p in f.parts)   # licenses/ de pypdfium2 : pdfium.txt…
                    and f.suffix not in (".py", ".pyc")]
        textes = [f"===== {f} =====\n{Path(f.locate()).read_text(encoding='utf-8', errors='replace')}" for f in fichiers
                  if Path(f.locate()).is_file()]
        if not textes:
            textes = [f"Licence : {licence or 'voir le projet'}\nProjet : {_projet(dist)}"]
        (SORTIE / "python" / f"{nom}-{version}.txt").write_text("\n\n".join(textes), encoding="utf-8")
        composants.append(dict(groupe="Bibliothèques Python", nom=nom, version=version, licence=licence or "voir le texte",
                               projet=_projet(dist), fichiers=[f"python/{nom}-{version}.txt"]))
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", SORTIE / "python" / "Python.txt")
    composants.append(dict(groupe="Bibliothèques Python", nom="Python", version=sys.version.split()[0], licence="PSF-2.0",
                           projet="https://www.python.org", fichiers=["python/Python.txt"]))


def _nuget(composants):
    sortie = subprocess.run(["dotnet", "list", str(RACINE / "outils-unreal"), "package", "--include-transitive"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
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
        (SORTIE / "fily-unreal" / "nuget" / f"{nom}-{version}.txt").write_text(
            f"Licence : {licence}\nCopyright : {champ('}copyright')}\nProjet : {champ('}projectUrl')}\n\n" + "\n".join(textes),
            encoding="utf-8")
        composants.append(dict(groupe="Bibliothèques .NET (fily-unreal)", nom=nom, version=version,
                               licence=licence or "voir le texte", projet=champ("}projectUrl"),
                               fichiers=[f"fily-unreal/nuget/{nom}-{version}.txt"]))
    for nom in ("LICENSE.txt", "ThirdPartyNotices.txt"):
        shutil.copyfile(DOTNET / nom, SORTIE / "fily-unreal" / f"dotnet-{nom}")
    composants.append(dict(groupe="Bibliothèques .NET (fily-unreal)", nom="Runtime .NET", version="10", licence="MIT",
                           projet="https://dotnet.microsoft.com",
                           fichiers=["fily-unreal/dotnet-LICENSE.txt", "fily-unreal/dotnet-ThirdPartyNotices.txt"]))


def main():
    shutil.rmtree(SORTIE, ignore_errors=True)
    for sous in ("python", "programmes", "fily-unreal/nuget", "polices"):
        (SORTIE / sous).mkdir(parents=True)
    for chemin, url in TEXTES.items():
        with urllib.request.urlopen(url, timeout=30) as r:
            (SORTIE / chemin).write_bytes(r.read())
    _webview2()
    shutil.copyfile(RACINE / "LICENSE.md", SORTIE / "Fily-LICENSE.md")
    import imageio_ffmpeg
    version_ffmpeg = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-version"], capture_output=True, text=True).stdout
    (SORTIE / "programmes" / "ffmpeg-LISEZMOI.txt").write_text(
        "ffmpeg est embarqué par imageio-ffmpeg, comme programme à part (ffmpeg-win-x86_64-*.exe).\n"
        "Cette version est compilée avec --enable-gpl --enable-version3 : elle est sous licence GPL 3 (ffmpeg-GPL-3.0.txt).\n"
        "Code source : https://ffmpeg.org/download.html ; compilation utilisée : https://www.gyan.dev/ffmpeg/builds/ ;\n"
        "paquet : https://github.com/imageio/imageio-ffmpeg\n\n" + version_ffmpeg, encoding="utf-8")
    composants = [
        dict(groupe="Fily", nom="Fily", version="", licence="PolyForm Noncommercial 1.0.0",
             role="Usage, modification et partage libres sans but commercial. Usage commercial réservé à son auteur.",
             projet="https://github.com/gossotjeanbaptiste/Fily", fichiers=["Fily-LICENSE.md"]),
        dict(groupe="Programmes à part", nom="ffmpeg", version=version_ffmpeg.split()[2].split("-")[0] if version_ffmpeg else "",
             licence="GPL-3.0", role="Audio et vidéo (conversion, page Télécharger une vidéo)", projet="https://ffmpeg.org",
             fichiers=["programmes/ffmpeg-GPL-3.0.txt", "programmes/ffmpeg-LISEZMOI.txt"]),
        dict(groupe="Programmes à part", nom="yt-dlp", version="", licence="Unlicense",
             role="Page Télécharger une vidéo", projet="https://github.com/yt-dlp/yt-dlp",
             fichiers=["programmes/yt-dlp-LICENSE.txt", "programmes/yt-dlp-THIRD_PARTY_LICENSES.txt"]),
        dict(groupe="Programmes à part", nom="Deno", version="2.9.9", licence="MIT",
             role="Moteur JavaScript de yt-dlp (YouTube)", projet="https://github.com/denoland/deno",
             fichiers=["programmes/deno-LICENSE.md"]),
        dict(groupe="Programmes à part", nom="IS-Net (isnet-general-use)", version="", licence="Apache-2.0",
             role="Modèle qui enlève le fond d'une image, téléchargé à la première. Apache 2.0 : licence du projet ; "
                  "ses images d'entraînement (DIS5K) sont réservées à un usage non commercial.",
             projet="https://github.com/xuebinqin/DIS", fichiers=["programmes/isnet-LICENSE.md"]),
        dict(groupe="Programmes à part", nom="whisper.cpp", version="1.9.2", licence="MIT", role="Page Sous-titres",
             projet="https://github.com/ggml-org/whisper.cpp", fichiers=["programmes/whisper.cpp-LICENSE.txt"]),
        dict(groupe="Programmes à part", nom="Whisper (small et large-v3-turbo)", version="", licence="MIT",
             role="Modèles qui écoutent la voix, téléchargés au premier usage", projet="https://github.com/openai/whisper",
             fichiers=["programmes/whisper-LICENSE.txt"]),
        dict(groupe="Programmes à part", nom="CUE4Parse", version="", licence="Apache-2.0",
             role="Page Unreal (programme fily-unreal)", projet="https://github.com/FabianFG/CUE4Parse",
             fichiers=["fily-unreal/CUE4Parse-LICENSE.txt", "fily-unreal/CUE4Parse-NOTICE.txt"]),
        dict(groupe="Programmes à part", nom="WebView2 (bibliothèques de liaison)", version=WEBVIEW2, licence="BSD-3-Clause",
             role="Fenêtre de Fily", projet="https://developer.microsoft.com/microsoft-edge/webview2",
             fichiers=["programmes/webview2-LICENSE.txt"]),
        dict(groupe="Police", nom="Geist", version="", licence="OFL-1.1", role="Police de l'interface",
             projet="https://vercel.com/font", fichiers=["polices/Geist-OFL.txt"]),
    ]
    _python(composants)
    _nuget(composants)
    for c in composants:   # noms de licence homogènes ; une adresse ou « LICENSE » renvoie au texte joint
        c["licence"] = re.sub(r" License$", "", c["licence"])
        if c["licence"].startswith("http") or c["licence"] == "LICENSE":
            c["licence"] = "voir le texte"
    (SORTIE / "composants.json").write_text(json.dumps(composants, ensure_ascii=False, indent=1), encoding="utf-8")
    lignes = [f"| {c['groupe']} | {c['nom']} | {c['version']} | {c['licence']} | "
              + ", ".join(f"`{f}`" for f in c["fichiers"]) + " |" for c in composants]
    (SORTIE / "LISEZMOI.md").write_text(
        "# Licences des composants de Fily\n\nFily embarque les programmes et bibliothèques ci-dessous. Chacun garde sa "
        "licence ; le texte complet est dans ce dossier. Dans Fily, le lien « Licences » de la page Convertir les "
        "présente sur une page.\nFichier généré par `python installeur/generer_licences.py` (avec `composants.json`).\n\n"
        "| Groupe | Composant | Version | Licence | Fichiers |\n|--------|-----------|---------|---------|----------|\n"
        + "\n".join(lignes) + "\n", encoding="utf-8")
    print(f"{len(composants)} composants dans {SORTIE}")


if __name__ == "__main__":
    main()
