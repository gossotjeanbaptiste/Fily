"""Page Sous-titres : écoute une vidéo ou un son avec whisper.cpp (whisper-cli.exe, programme à part, partie facultative de
l'installeur), puis écrit les lignes corrigées. Rien ne part sur Internet : seul le modèle est récupéré, une fois."""
import parametres

_DEPOT = "https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/"
# Mesuré sur 3 min de voix française (Core Ultra 5 125H) : 42 s et 213 s, textes équivalents. Écarté : « base » (148 Mo, 20 s), qui
# répète une phrase inventée pendant la moitié de l'enregistrement.
MODELES = {
    "rapide": ("ggml-small-q5_1.bin", "ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb", "190 Mo"),
    "precis": ("ggml-large-v3-turbo-q5_0.bin", "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2", "570 Mo"),
}
DOSSIER = parametres.FICHIER.parent   # %LOCALAPPDATA%\Fily, comme les autres modèles
# langues proposées : code de whisper, code à trois lettres des pistes d'une vidéo
LANGUES = {"fr": "fra", "en": "eng", "es": "spa", "de": "deu", "it": "ita", "pt": "por", "nl": "nld", "pl": "pol", "ru": "rus",
           "uk": "ukr", "tr": "tur", "ar": "ara", "zh": "zho", "ja": "jpn", "ko": "kor"}
FORMATS = ("srt", "vtt", "txt", "video", "incruste")   # video : piste à activer ; incruste : texte dessiné dans l'image
CARACTERES = 84   # par sous-titre : deux lignes de 42, l'usage des chaînes et des plateformes
# vidéo de sortie : codec des sous-titres ; les autres formats ne savent pas en contenir, leur contenu passe en MKV sans réencodage
AVEC_PISTE = {"mp4": "mov_text", "mov": "mov_text", "webm": "webvtt", "mkv": "srt"}

# sous-titres incrustés, écrits comme le veut le format ASS : couleur (bleu, vert, rouge) et place sur un pavé numérique
COULEURS = {"blanc": "&H00FFFFFF", "jaune": "&H0030E0FF"}
POSITIONS = {"bas": 2, "milieu": 5, "haut": 8}

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par transcription.nom
from .whisper_exe import whisper_exe  # noqa: E402,F401
from ._ecouter import _ecouter  # noqa: E402,F401
from ._ecrire import _ecrire  # noqa: E402,F401
from ._ecrire_ass import _ecrire_ass  # noqa: E402,F401
from ._filtre_incruste import _filtre_incruste  # noqa: E402,F401
from .apercu_incruste import apercu_incruste  # noqa: E402,F401
from .modeles_presents import modeles_presents  # noqa: E402,F401
from .transcrire import transcrire  # noqa: E402,F401
from .creer_sous_titres import creer_sous_titres  # noqa: E402,F401
