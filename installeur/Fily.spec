# -*- mode: python ; coding: utf-8 -*-
# Compilation de Fily.exe (dossier dist/Fily/) :
#     python -m PyInstaller installeur/Fily.spec --noconfirm
# Le .msi est ensuite fabriqué à partir de ce dossier par WiX (installeur/Fily.wxs).
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

RACINE = Path(SPECPATH).resolve().parent

a = Analysis(
    [str(RACINE / "fily" / "__main__.py")],
    pathex=[str(RACINE)],
    datas=[(str(RACINE / "fily" / "static"), "fily/static")]
          + collect_data_files("imageio_ffmpeg"),          # ffmpeg.exe embarqué (audio / vidéo)
    binaries=collect_dynamic_libs("pillow_heif"),          # photos HEIC d'iPhone
    hiddenimports=["fily.app", "fily.convert", "pillow_heif", "openpyxl"],
    excludes=["tkinter", "pytest", "IPython", "numpy"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Fily",
    icon=str(RACINE / "fily" / "static" / "favicon.ico"),
    console=False,         # pas de fenêtre noire : Fily s'ouvre dans le navigateur, « Quitter » l'arrête
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Fily", upx=False)
