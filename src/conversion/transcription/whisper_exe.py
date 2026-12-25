import sys
from pathlib import Path


def whisper_exe():
    """whisper-cli.exe : embarqué dans Fily, sinon récupéré dans outils/whisper (None si la partie n'est pas installée)."""
    racine = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3] / "outils"))
    exe = racine / "whisper" / "whisper-cli.exe"
    return exe if exe.exists() else None
