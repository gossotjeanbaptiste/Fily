# -*- mode: python ; coding: utf-8 -*-
# Compilation de Fily.exe (dossier dist/Fily/) :
#     python -m PyInstaller installeur/Fily.spec --noconfirm
# Le .msi est ensuite fabriqué à partir de ce dossier par WiX (installeur/Fily.wxs).
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

RACINE = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(RACINE / "src" / "__main__.py")],      # python src (fily.py, à la racine, ne sert que depuis le code)
    pathex=[str(RACINE / "src")],               # les paquets du code (fily, formats, conversion, web) sont dans src/
    datas=[(str(RACINE / "web" / "templates"), "web/templates"),
           (str(RACINE / "web" / "langues"), "web/langues"),
           (str(RACINE / "licences"), "licences"),          # licences des composants embarqués
           (str(RACINE / "src" / "conversion" / "lecture" / "lire.ps1"), "conversion/lecture"),   # page Texte
           (str(RACINE / "web" / "static"), "web/static")]
          + collect_data_files("imageio_ffmpeg")           # ffmpeg.exe embarqué (audio / vidéo)
          + collect_data_files("docx")                     # modèle de document Word vide
          + collect_data_files("pypdfium2_raw")            # version de pdfium (PDF en entrée)
          + collect_data_files("rawpy")                    # photos RAW (LibRaw)
          + collect_data_files("trimesh")                  # modèles 3D (schémas et réglages de trimesh)
          + collect_data_files("xhtml2pdf") + collect_data_files("reportlab"),   # CSS par défaut et polices du PDF
    binaries=collect_dynamic_libs("pillow_heif")           # photos HEIC d'iPhone
             + collect_dynamic_libs("pypdfium2_raw")       # pdfium.dll (PDF en entrée)
             + collect_dynamic_libs("rawpy") + collect_dynamic_libs("imagecodecs") + collect_dynamic_libs("resvg_py")   # RAW, JPEG XL, SVG
             # Python 3.15 : les modules « abi3t » (resvg-py) chargent python3t.dll, rangée à part ; absente en 3.12
             + [(str(p), ".") for p in (Path(sys.base_prefix) / "abi3t-compat").glob("python3t.dll")]
             + [(str(RACINE / "outils" / "yt-dlp.exe"), "."),    # liens vidéo (python installeur/recuperer_yt_dlp.py)
                (str(RACINE / "build" / "fily-unreal" / "fily-unreal.exe"), ".")],   # assets Unreal (dotnet publish outils-unreal)
    # modules chargés par leur nom (PyInstaller ne les voit pas) : extensions Markdown, codes-barres de reportlab (PDF)
    hiddenimports=["pillow_heif", "openpyxl", "pystray._win32", "webview.platforms.winforms", "clr", "resvg_py", "rawpy", "imagecodecs._jpegxl", "imagecodecs._shared",
                                                                 "imagecodecs._shared_cython", "imagecodecs.imagecodecs"] + collect_submodules("markdown.extensions")
                  + collect_submodules("reportlab.graphics.barcode")
                  + collect_submodules("trimesh.exchange") + ["networkx"],   # formats 3D chargés à la demande ; 3MF
    excludes=["tkinter", "pytest", "IPython"],   # numpy : rawpy et imagecodecs en ont besoin
    noarchive=False,
)
a.binaries = [b for b in a.binaries if "opencv_videoio_ffmpeg" not in b[0]]   # vidéos d'OpenCV, inutiles : 41 Mo
# page Sous-titres (python installeur/recuperer_whisper.py), rangée à part : une partie facultative de l'installeur. Ajoutée après
# l'analyse, sinon PyInstaller recopie ses DLL à côté des autres
whisper = list((RACINE / "outils" / "whisper").glob("*"))
if not whisper:
    raise SystemExit("outils/whisper est vide : lancez d'abord python installeur/recuperer_whisper.py")
a.datas += [(f"whisper/{p.name}", str(p), "DATA") for p in whisper]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Fily",
    icon=str(RACINE / "web" / "static" / "img" / "favicon.ico"),
    console=False,         # pas de fenêtre noire : Fily a la sienne (src/fenetre/), « Quitter » l'arrête
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Fily", upx=False)
