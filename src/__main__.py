"""python src : point d'entrée unique de Fily (c'est lui qui devient Fily.exe).
python fily.py (le lanceur gardé à la racine du projet) passe par ici."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # paquets du code (src/)

import fily  # noqa: E402

if __name__ == "__main__":
    sys.exit(fily.main())
