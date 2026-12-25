"""Formats pris en charge : familles, extensions acceptées, formats de sortie possibles."""
try:  # photos d'iPhone (HEIC/HEIF)
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF = True
except ImportError:
    HEIF = False

from PIL import features

ENTREES = {
    "image": {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tif", "tiff", "ico", "dds",   # dds : textures de jeux vidéo
              "svg", "psd", "jxl", "dng", "cr2", "cr3", "nef", "arw"}   # vectoriel, Photoshop, JPEG XL, photos RAW
             | ({"heic", "heif"} if HEIF else set())
             | ({"avif"} if features.check("avif") else set()),
    "audio": {"mp3", "wav", "flac", "ogg", "m4a", "aac", "opus", "wma"},
    "video": {"mp4", "webm", "mkv", "mov", "avi", "wmv", "flv", "m4v", "ogv"},
    "data": {"csv", "tsv", "json", "xlsx", "xlsm", "xls", "ods", "yaml", "yml", "toml", "xml"},
    "document": {"md", "markdown", "txt", "html", "htm", "docx", "epub"},
    "pdf": {"pdf"},
    "email": {"eml", "msg"},
    "bureautique": {"doc", "odt", "rtf", "pptx", "odp"},   # par un LibreOffice installé
    "modele3d": {"stl", "3mf", "obj", "ply", "glb", "off"},
    "impression": {"bgcode"},   # G-code binaire de Prusa (imprimantes 3D)
    "soustitres": {"srt", "vtt", "ass", "ssa"},
    "archive": {"zip", "7z", "tar", "tgz", "gz"},   # gz : seulement un .tar.gz, voir detection._gz
    "unreal": {"uasset", "umap"},   # assets de jeux Unreal Engine (fily-unreal.exe)
}
_AUDIO = ["mp3", "wav", "flac", "ogg", "m4a"]
SORTIES = {
    "image": ["png", "jpg", "webp", "bmp", "gif", "tiff", "ico", "pdf"] + (["avif"] if features.check("avif") else []),
    "audio": _AUDIO,
    "video": ["mp4", "webm", "mkv", "mov", "avi", "gif"] + _AUDIO,
    "data": ["csv", "json", "xlsx"],
    "document": ["html", "pdf", "docx", "md", "txt"],   # page HTML avec son style, PDF, Word, Markdown, texte brut
    "email": ["html", "pdf", "txt"],   # en-têtes, corps et liste des pièces jointes
    "bureautique": ["pdf", "png", "jpg", "webp"],   # PDF, ou ses pages en images
    "pdf": ["png", "jpg", "webp", "txt", "docx"],   # une image par page, son texte, un Word sans la mise en page
    "modele3d": ["stl", "3mf", "obj", "glb", "ply"],   # 3MF et GLB gardent les objets séparés
    "impression": ["gcode", "png"],   # G-code texte, ou l'image d'aperçu ; pas de modèle 3D : le fichier n'en contient pas
    "soustitres": ["srt", "vtt", "ass"],
    "archive": ["zip", "tgz"],
    "unreal": ["auto"],   # selon le contenu : texture en PNG, modèle en GLB, son en WAV, le reste en JSON
}
# sorties en plus pour ces seules extensions, faites par LibreOffice : absentes de l'interface s'il n'est pas installé
PAR_LIBREOFFICE = {**dict.fromkeys(("doc", "odt", "rtf"), ["docx"]), **dict.fromkeys(("xlsx", "xlsm", "xls", "ods"), ["pdf"])}
SYNONYMES = {"jpeg": "jpg", "tif": "tiff", "heif": "heic", "markdown": "md", "htm": "html", "umap": "uasset", "yml": "yaml", "gz": "tgz"}   # même format, autre nom

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par formats.nom
from .extension import extension  # noqa: E402,F401
from .famille import famille  # noqa: E402,F401
from .cibles import cibles  # noqa: E402,F401
from .catalogue import catalogue  # noqa: E402,F401
