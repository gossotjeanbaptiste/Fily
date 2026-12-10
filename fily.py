"""Lanceur de Fily gardé à la racine : fait comme « python src » (le code est dans src/)."""
import runpy
from pathlib import Path

if __name__ == "__main__":      # importé par erreur : ne lance rien
    runpy.run_path(str(Path(__file__).resolve().parent / "src"), run_name="__main__")
