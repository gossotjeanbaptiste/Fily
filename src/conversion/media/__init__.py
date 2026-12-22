"""Conversions audio et vidéo avec ffmpeg (embarqué par imageio-ffmpeg), avec suivi de l'avancement."""
import os
import subprocess
import sys

SANS_FENETRE = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # pas de console qui clignote

# options ffmpeg par format de sortie ; l'image des formats de CODECS se règle dans les Paramètres (_essais)
ARGUMENTS = {
    "gif": ["-vf", "fps=12,scale='min(640,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", "-an"],
    "webm": ["-c:a", "libopus"],
    "mp4": ["-c:a", "aac", "-movflags", "+faststart"],
    "mov": ["-c:a", "aac"],
    "mkv": ["-c:a", "aac"],
    "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame"],
    "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    "wav": ["-vn", "-c:a", "pcm_s16le"],
    "flac": ["-vn", "-c:a", "flac"],
    "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "5"],
    "m4a": ["-vn", "-c:a", "aac", "-b:a", "192k"],
}
# codecs vidéo proposés par format de sortie ; le premier sert quand le codec réglé n'y va pas
CODECS = {"mp4": ("h264", "h265", "av1"), "mkv": ("h264", "h265", "av1"), "mov": ("h264", "h265"), "webm": ("vp9", "av1")}
# codecs (noms de ffmpeg) copiés sans réencodage par format de sortie
COPIABLES = {"mp4": {"h264", "hevc", "av1"}, "mov": {"h264", "hevc"}, "webm": {"vp8", "vp9", "av1"},
             "mkv": {"h264", "hevc", "av1", "vp8", "vp9", "mpeg4", "mpeg2video"}}
# petit PC (4 cœurs logiques au plus) : deux fois plus rapide, pour environ 3 points de VMAF en moins
PRESET_H264 = "veryfast" if (os.cpu_count() or 2) <= 4 else "fast"
# encodeur : options (Q : la qualité), puis la qualité de chaque niveau. Niveaux alignés par mesure
# VMAF (environ 75, 86, 91 et 94) sur une scène animée en 1080p ; VP9 garde son réglage d'origine en « équilibrée ».
PROCESSEUR = {
    "h264": (["-c:v", "libx264", "-preset", PRESET_H264, "-crf", "Q"], {"legere": 28, "equilibree": 23, "haute": 19, "maximale": 15}),
    "h265": (["-c:v", "libx265", "-preset", "fast", "-crf", "Q"], {"legere": 29, "equilibree": 23, "haute": 19, "maximale": 15}),
    "av1": (["-c:v", "libaom-av1", "-usage", "realtime", "-cpu-used", "8", "-row-mt", "1", "-b:v", "0", "-crf", "Q"],
            {"legere": 45, "equilibree": 36, "haute": 28, "maximale": 18}),
    "vp9": (["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1", "-tile-columns", "2", "-b:v", "0", "-crf", "Q"],
            {"legere": 42, "equilibree": 32, "haute": 25, "maximale": 16}),
}
# -maxrate très haut : sans lui, NVENC plafonne le débit et les scènes rapides se dégradent
_NVENC = ["-preset", "p5", "-rc", "vbr", "-b:v", "0", "-maxrate", "400M", "-bufsize", "800M", "-cq", "Q"]
_AMF = ["-quality", "balanced", "-rc", "cqp", "-bf", "0", "-qp_i", "Q", "-qp_p", "Q"]
# cartes graphiques, essayées dans cet ordre : NVIDIA, Intel, AMD
# shortcut: niveaux Intel et AMD provisoires, à aligner avec outils/essayer_carte.py sur un PC qui a ces puces
CARTES = (
    {"h264": (["-c:v", "h264_nvenc", *_NVENC], {"legere": 32, "equilibree": 26, "haute": 22, "maximale": 18}),
     "h265": (["-c:v", "hevc_nvenc", *_NVENC], {"legere": 32, "equilibree": 26, "haute": 22, "maximale": 18}),
     "av1": (["-c:v", "av1_nvenc", *_NVENC], {"legere": 41, "equilibree": 33, "haute": 27, "maximale": 21})},
    {codec: (["-c:v", nom, "-preset", "medium", "-global_quality", "Q"], {"legere": 29, "equilibree": 24, "haute": 20, "maximale": 16})
     for codec, nom in (("h264", "h264_qsv"), ("h265", "hevc_qsv"), ("av1", "av1_qsv"))},
    {"h264": (["-c:v", "h264_amf", *_AMF], {"legere": 29, "equilibree": 24, "haute": 20, "maximale": 16}),
     "h265": (["-c:v", "hevc_amf", *_AMF], {"legere": 29, "equilibree": 24, "haute": 20, "maximale": 16}),
     "av1": (["-c:v", "av1_amf", *_AMF], {"legere": 180, "equilibree": 144, "haute": 112, "maximale": 72})},   # QP sur 255
)

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par media.nom
from .ffmpeg_exe import ffmpeg_exe  # noqa: E402,F401
from ._entete import _entete  # noqa: E402,F401
from .duree import duree  # noqa: E402,F401
from .pistes import pistes  # noqa: E402,F401
from ._meilleure import _meilleure  # noqa: E402,F401
from ._possible import _possible  # noqa: E402,F401
from ._defaut import _defaut  # noqa: E402,F401
from ._carte import _carte  # noqa: E402,F401
from ._options import _options  # noqa: E402,F401
from ._essais import _essais  # noqa: E402,F401
from .codecs_carte import codecs_carte  # noqa: E402,F401
from .convertir_media import convertir_media  # noqa: E402,F401
