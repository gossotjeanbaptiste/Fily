"""Conversions de Fily, toutes locales : images (Pillow), audio/vidéo (ffmpeg), données (CSV, JSON, XLSX)."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par conversion.nom
from .erreur import ErreurConversion  # noqa: E402,F401
from .convertir import convertir  # noqa: E402,F401
