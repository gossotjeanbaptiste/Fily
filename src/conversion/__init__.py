"""Conversions de Fily, toutes locales : images (Pillow), audio/vidéo (ffmpeg), données (CSV, JSON, XLSX),
documents (Markdown, texte vers HTML, PDF, Word), PDF (pages en images, texte, Word)."""

DISQUE_PLEIN = "Le disque est plein : libérez de la place, puis recommencez."

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par conversion.nom
from .erreur import ErreurConversion  # noqa: E402,F401
from ._nom_libre import _nom_libre  # noqa: E402,F401
from ._decoder import _decoder  # noqa: E402,F401
from ._recuperer_modele import _recuperer_modele  # noqa: E402,F401
from .convertir import convertir  # noqa: E402,F401
