"""Conversions audio et vidéo avec ffmpeg (embarqué par imageio-ffmpeg), avec suivi de l'avancement."""
import os
import subprocess
import sys

SANS_FENETRE = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # pas de console qui clignote

# options ffmpeg par format de sortie ; l'image des formats de CODECS se règle dans les Paramètres (_essais)
ARGUMENTS = {
    "gif": ["-vf", "fps=12,scale='min(640,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", "-an"],
    # aformat : Opus refuse la disposition « 5.1(side) » des sons AC3, courante dans les films ; ramenée à une qu'il accepte
    "webm": ["-c:a", "libopus", "-af", "aformat=channel_layouts=7.1|6.1|5.1|5.0|quad|3.0|stereo|mono"],
    "mp4": ["-c:a", "aac", "-movflags", "+faststart"],
    "mov": ["-c:a", "aac"],
    "mkv": ["-c:a", "aac"],
    "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame"],
    "mp3": ["-c:a", "libmp3lame", "-q:a", "2", "-id3v2_version", "3"],   # en version 4 (défaut), Windows ne montre pas la pochette
    "wav": ["-c:a", "pcm_s16le"],
    "flac": ["-c:a", "flac"],
    "ogg": ["-c:a", "libvorbis", "-q:a", "5"],
    "m4a": ["-c:a", "aac", "-b:a", "192k"],
}
AVEC_POCHETTE = ("mp3", "flac", "m4a")   # sons où ffmpeg sait ranger la pochette de l'album
# H.264, H.265 et AV1 veulent une taille paire : au plus un pixel de bord en moins, rien si elle l'est déjà
TAILLE_PAIRE = "crop=trunc(iw/2)*2:trunc(ih/2)*2:0:0"
# codecs vidéo proposés par format de sortie ; le premier sert quand le codec réglé n'y va pas
CODECS = {"mp4": ("h264", "h265", "av1"), "mkv": ("h264", "h265", "av1"), "mov": ("h264", "h265"), "webm": ("vp9", "av1")}
# codecs (noms de ffmpeg) copiés sans réencodage par format de sortie
COPIABLES = {"mp4": {"h264", "hevc", "av1"}, "mov": {"h264", "hevc"}, "webm": {"vp8", "vp9", "av1"},
             "mkv": {"h264", "hevc", "av1", "vp8", "vp9", "mpeg4", "mpeg2video"}}
# petit PC (4 cœurs logiques au plus) : deux fois plus rapide, pour environ 3 points de VMAF en moins
PRESET_H264 = "veryfast" if (os.cpu_count() or 2) <= 4 else "fast"
# encodeur : options ({} : la qualité), puis la qualité de chaque niveau. Niveaux alignés par mesure VMAF (environ 75, 86, 91 et 94) sur
# une scène animée en 1080p ; VP9 garde son réglage d'origine en « équilibrée ».
PROCESSEUR = {
    "h264": (["-c:v", "libx264", "-preset", PRESET_H264, "-crf", "{}"], {"legere": 28, "equilibree": 23, "haute": 19, "maximale": 15}),
    "h265": (["-c:v", "libx265", "-preset", "fast", "-crf", "{}"], {"legere": 29, "equilibree": 23, "haute": 19, "maximale": 15}),
    "av1": (["-c:v", "libaom-av1", "-usage", "realtime", "-cpu-used", "8", "-row-mt", "1", "-b:v", "0", "-crf", "{}"],
            {"legere": 45, "equilibree": 36, "haute": 28, "maximale": 18}),
    "vp9": (["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1", "-tile-columns", "2", "-b:v", "0", "-crf", "{}"],
            {"legere": 42, "equilibree": 32, "haute": 25, "maximale": 16}),
}
# -maxrate très haut : sans lui, NVENC plafonne le débit et les scènes rapides se dégradent
_NVENC = ["-preset", "p5", "-rc", "vbr", "-b:v", "0", "-maxrate", "400M", "-bufsize", "800M", "-cq", "{}"]
NVIDIA = {
    "h264": (["-c:v", "h264_nvenc", *_NVENC], {"legere": 32, "equilibree": 26, "haute": 22, "maximale": 18}),
    "h265": (["-c:v", "hevc_nvenc", *_NVENC], {"legere": 32, "equilibree": 26, "haute": 22, "maximale": 18}),
    "av1": (["-c:v", "av1_nvenc", *_NVENC], {"legere": 41, "equilibree": 33, "haute": 27, "maximale": 21}),
}
# global_quality seul (mode ICQ) : avec -maxrate, Quick Sync passe en CQP et ignore le réglage. Niveaux alignés par VMAF
# sur ceux du processeur, sur une puce Arc intégrée (Core Ultra 5 125H) et deux extraits filmés (1080p et 1920x800).
_QSV = ["-preset", "medium", "-global_quality", "{}"]
INTEL = {
    "h264": (["-c:v", "h264_qsv", *_QSV], {"legere": 27, "equilibree": 22, "haute": 18, "maximale": 14}),
    "h265": (["-c:v", "hevc_qsv", *_QSV], {"legere": 28, "equilibree": 23, "haute": 20, "maximale": 16}),
    "av1": (["-c:v", "av1_qsv", *_QSV], {"legere": 33, "equilibree": 28, "haute": 24, "maximale": 20}),
}
# Quantification constante (CQP) : son échelle vient de la norme de chaque codec, pas du fabricant.
# shortcut: jamais essayé sur un PC AMD, niveaux estimés avec le CQP d'une puce Intel ; à recalibrer sur un vrai PC AMD
AMD = {
    "h264": (["-c:v", "h264_amf", "-rc", "cqp", "-qp_i", "{}", "-qp_p", "{}", "-qp_b", "{}"],
             {"legere": 28, "equilibree": 23, "haute": 19, "maximale": 16}),
    "h265": (["-c:v", "hevc_amf", "-rc", "cqp", "-qp_i", "{}", "-qp_p", "{}"],
             {"legere": 29, "equilibree": 24, "haute": 21, "maximale": 18}),
    "av1": (["-c:v", "av1_amf", "-rc", "cqp", "-qp_i", "{}", "-qp_p", "{}", "-qp_b", "{}"],   # échelle de 0 à 255
            {"legere": 142, "equilibree": 104, "haute": 66, "maximale": 35}),
}
# Encodeur de Windows (Media Foundation) : il passe par le pilote de la carte sans exiger une version récente. Il sert aux GTX 700,
# 900 et 1000, arrêtées au pilote 580 alors que NVENC dans ffmpeg 9 veut le 610. Il ne prend l'image qu'en nv12 (le yuv420p rangé autrement).
# shortcut: niveaux mesurés (VMAF) sur une puce Intel, jamais essayés sur une GTX ; à recalibrer sur une vraie
_MF = ["-hw_encoding", "1", "-rate_control", "quality", "-quality", "{}", "-pix_fmt", "nv12"]
WINDOWS = {
    "h264": (["-c:v", "h264_mf", *_MF], {"legere": 45, "equilibree": 60, "haute": 75, "maximale": 90}),
    "h265": (["-c:v", "hevc_mf", *_MF], {"legere": 45, "equilibree": 60, "haute": 75, "maximale": 90}),
}
CARTES = [NVIDIA, INTEL, AMD, WINDOWS]   # essayées dans cet ordre ; celle qui manque échoue aussitôt

# page Couper : proportions de l'image assemblée (None : entière, celles de la première vidéo), rotations et traitements du son
CADRAGES = {"origine": None, "vertical": 9 / 16, "carre": 1}
TOURS = {0: [], 90: ["transpose=1"], 180: ["hflip", "vflip"], 270: ["transpose=2"]}
SONS = {"garder": "", "normal": ",loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "retirer": ""}   # loudnorm travaille à 192 kHz

# MOV n'écrit que les codes de langue de l'ancienne table Mac : « fra » oui, « fre » non ; « ger » oui, « deu » non
# shortcut: seules les langues courantes sont traduites, compléter si une autre langue se perd en MOV
LANGUE_MOV = {"fre": "fra", "deu": "ger", "nld": "dut", "ell": "gre", "isl": "ice", "zho": "chi"}

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par media.nom
from .ffmpeg_exe import ffmpeg_exe  # noqa: E402,F401
from ._entete import _entete  # noqa: E402,F401
from .duree import duree  # noqa: E402,F401
from .pistes import pistes  # noqa: E402,F401
from ._meilleure import _meilleure  # noqa: E402,F401
from ._possible import _possible  # noqa: E402,F401
from ._defaut import _defaut  # noqa: E402,F401
from ._carte import _carte  # noqa: E402,F401
from ._essais import _essais  # noqa: E402,F401
from ._lancer import _lancer  # noqa: E402,F401
from ._echec import _echec  # noqa: E402,F401
from ._taille_affichee import _taille_affichee  # noqa: E402,F401
from ._filtre_clip import _filtre_clip  # noqa: E402,F401
from .codecs_carte import codecs_carte  # noqa: E402,F401
from .pilote_ancien import pilote_ancien  # noqa: E402,F401
from .convertir_media import convertir_media  # noqa: E402,F401
from .couper_media import couper_media  # noqa: E402,F401
from .assembler_media import assembler_media  # noqa: E402,F401
