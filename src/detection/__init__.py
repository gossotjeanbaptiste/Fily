"""Détection du vrai format d'un fichier d'après son contenu (signatures binaires, « nombres magiques »).

On ne fait jamais confiance à l'extension : un fichier est ouvert et ses premiers octets (et les derniers, pour les
archives ZIP dont la liste des fichiers est à la fin) disent ce qu'il est. Exemples de signatures :
    PNG  89 50 4E 47 (« .PNG »)      JPG  FF D8 FF            GIF  « GIF89a »        PDF  « %PDF »
    ZIP  « PK\x03\x04 »             (XLSX, DOCX : des ZIP qui contiennent xl/ ou word/)
    OGG  « OggS »                    FLAC « fLaC »            MP3  « ID3 » ou FF FB  WAV/AVI/WEBP « RIFF »
    MP4, MOV, M4A, HEIC, AVIF, CR3 : « ftyp » à l'octet 4, suivi d'une marque (isom, qt, M4A, heic, avif, crx…)
    GZIP 1F 8B (TGZ s'il contient un TAR)             TAR  « ustar » à l'octet 257
    PSD  « 8BPS »                    JXL  FF 0A ou « JXL »    TIFF « II*\0 » (et les RAW DNG, CR2, NEF, ARW qui en ont la forme)
Le texte (CSV, JSON, YAML, Markdown) n'a pas de signature : il est reconnu à sa forme, l'extension ne servant qu'à
départager (un CSV et un texte brut peuvent se ressembler).
"""
TAILLE = 64 * 1024   # octets lus au début et à la fin du fichier

# formats reconnus mais que Fily ne convertit pas : nom affiché à l'utilisateur
NON_PRIS_EN_CHARGE = {
    "rar": "archive RAR", "gzip": "fichier compressé GZip",
    "exe": "programme Windows",
    "ppt": "ancienne présentation PowerPoint", "jar": "archive Java",
}

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par detection.nom
from ._riff import _riff  # noqa: E402,F401
from ._tiff import _tiff  # noqa: E402,F401
from ._iso_bmff import _iso_bmff  # noqa: E402,F401
from ._ebml import _ebml  # noqa: E402,F401
from ._ogg import _ogg  # noqa: E402,F401
from ._asf import _asf  # noqa: E402,F401
from ._zip import _zip  # noqa: E402,F401
from ._gz import _gz  # noqa: E402,F401
from ._ole import _ole  # noqa: E402,F401
from ._mpeg import _mpeg  # noqa: E402,F401
from ._binaire import _binaire  # noqa: E402,F401
from ._stl_binaire import _stl_binaire  # noqa: E402,F401
from ._ressemble_obj import _ressemble_obj  # noqa: E402,F401
from ._decoder_texte import _decoder_texte  # noqa: E402,F401
from ._ressemble_csv import _ressemble_csv  # noqa: E402,F401
from ._ressemble_eml import _ressemble_eml  # noqa: E402,F401
from ._texte import _texte  # noqa: E402,F401
from .detecter import detecter  # noqa: E402,F401
from .detecter_fichier import detecter_fichier  # noqa: E402,F401
