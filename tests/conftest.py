"""Socle commun des tests : rend importables les paquets du code (src/)."""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import langue  # noqa: E402

langue.courante = lambda: "fr"   # ni les Paramètres ni le Windows de ce PC (ceux de GitHub sont en anglais) ne changent les textes attendus
