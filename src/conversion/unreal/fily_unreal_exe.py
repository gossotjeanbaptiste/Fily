import sys
from pathlib import Path


def fily_unreal_exe():
    """fily-unreal.exe : embarqué dans Fily, sinon compilé depuis le code dans build/fily-unreal (None si absent)."""
    racine = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3] / "build" / "fily-unreal"))
    exe = racine / "fily-unreal.exe"
    return exe if exe.exists() else None
