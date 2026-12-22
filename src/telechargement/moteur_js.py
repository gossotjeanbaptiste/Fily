import sys
from pathlib import Path


def moteur_js():
    """Options de yt-dlp pour le moteur JavaScript embarqué (Deno) : YouTube cache ses adresses derrière des
    calculs en JavaScript. Vide s'il manque : yt-dlp fait alors sans, avec moins de formats."""
    deno = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2] / "outils")) / "deno.exe"
    return ["--js-runtimes", f"deno:{deno}"] if deno.exists() else []
