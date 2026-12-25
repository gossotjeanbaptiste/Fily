"""Page Alléger : un fichier réduit à ce qu'un site demande (poids, formats, pixels), chaque sorte à sa façon. Les images
sont faites par images.alleger_image."""
import formats

# formats de sortie proposés par famille, du préféré au dernier recours ; les autres fichiers gardent leur format
ACCEPTES = {"image": [f for f in ("jpg", "webp", "avif", "png", "pdf") if f in formats.SORTIES["image"]],
            "video": ["mp4", "webm", "mov", "mkv"], "audio": ["mp3", "m4a", "ogg"]}
OFFICE = {"docx", "pptx", "xlsx", "xlsm", "odt", "ods", "odp"}   # des ZIP, dont les images se recompressent
TEXTES = {"csv", "tsv", "json", "yaml", "toml", "xml", "md", "txt", "html", "srt", "vtt", "ass", "ssa"}
# images rangées dans un document, du moins au plus abîmé : (plus grand côté en pixels, qualité JPEG)
NIVEAUX = [(3000, 88), (2400, 82), (2000, 75), (1600, 68), (1200, 60), (900, 50), (640, 42)]
# bits par pixel d'une vidéo en deux passes : correct, et le minimum avant que l'image ne se défasse
BITS_CORRECTS, BITS_MINIMUM = 0.045, 0.015
DEBITS_SON = [320, 256, 224, 192, 160, 128, 112, 96, 80, 64, 56, 48, 40, 32]   # kb/s, ceux que le MP3 accepte

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par allegement.nom
from .refus import refus  # noqa: E402,F401
from ._bilan import _bilan  # noqa: E402,F401
from ._impossible import _impossible  # noqa: E402,F401
from ._duree import _duree  # noqa: E402,F401
from ._vue_video import _vue_video  # noqa: E402,F401
from ._en_parallele import _en_parallele  # noqa: E402,F401
from ._recompresser import _recompresser  # noqa: E402,F401
from ._premier_niveau import _premier_niveau  # noqa: E402,F401
from ._pdf_allege import _pdf_allege  # noqa: E402,F401
from ._office_allege import _office_allege  # noqa: E402,F401
from .alleger_video import alleger_video  # noqa: E402,F401
from .alleger_son import alleger_son  # noqa: E402,F401
from .alleger_pdf import alleger_pdf  # noqa: E402,F401
from .alleger_office import alleger_office  # noqa: E402,F401
from .alleger_stl import alleger_stl  # noqa: E402,F401
from .alleger import alleger  # noqa: E402,F401
