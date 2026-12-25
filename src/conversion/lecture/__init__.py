"""Page Texte : lire le texte d'une image ou d'un PDF scanné avec le moteur de Windows (Windows.Media.Ocr, appelé par
PowerShell : rien à embarquer ni à télécharger), puis en faire un texte, un Word ou un PDF au texte sélectionnable."""
from pathlib import Path

SCRIPT = Path(__file__).with_name("lire.ps1")
FORMATS = ("pdf", "docx", "txt")
DPI, COTE_MAX = 300, 10_000   # définition des pages lues ; le moteur refuse une image plus grande
DEJA_LISIBLE = 50             # lettres : au-delà, la page d'un PDF a déjà son texte, plus sûr qu'une relecture

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par lecture.nom
from ._powershell import _powershell  # noqa: E402,F401
from .langues import langues  # noqa: E402,F401
from ._reconnaitre import _reconnaitre  # noqa: E402,F401
from ._en_rangees import _en_rangees  # noqa: E402,F401
from ._aligner import _aligner  # noqa: E402,F401
from ._poser_texte import _poser_texte  # noqa: E402,F401
from .lire_texte import lire_texte  # noqa: E402,F401
from .creer_texte import creer_texte  # noqa: E402,F401
