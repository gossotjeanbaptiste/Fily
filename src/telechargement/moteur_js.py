import sys
from pathlib import Path


def moteur_js():
    """Options de yt-dlp pour le moteur JavaScript embarqué (QuickJS-NG) : YouTube cache ses adresses derrière des
    calculs en JavaScript. Vide s'il manque : yt-dlp fait alors sans, avec moins de formats."""
    qjs = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2] / "outils")) / "qjs.exe"
    return ["--js-runtimes", f"quickjs:{qjs}"] if qjs.exists() else []
