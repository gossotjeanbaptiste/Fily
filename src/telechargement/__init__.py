"""Téléchargement d'une vidéo ou d'un son depuis un lien (YouTube, TikTok, Instagram…) avec yt-dlp,
programme à part embarqué dans Fily et copié dans %LOCALAPPDATA%\\Fily pour pouvoir se mettre à jour seul."""
import os
from pathlib import Path

DOSSIER = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Fily"
VIDEO = ["mp4", "webm", "mkv"]                 # formats que yt-dlp produit lui-même
AUDIO = ["mp3", "m4a", "wav", "flac", "ogg"]
MAX_PLAYLIST = 200
# moteur JavaScript de yt-dlp, récupéré au premier lien. Pour changer de version : numéro, empreinte publiée par GitHub
# sur la page de la version, et licences/ (installeur/generer_licences.py)
DENO_VERSION = "2.9.9"
DENO = f"https://github.com/denoland/deno/releases/download/v{DENO_VERSION}/deno-x86_64-pc-windows-msvc.zip"
DENO_SHA256 = "efdeb5d780faba02b4af2dddaaae6b360c188f97f0e43774df56e0240b7aeade"
DENO_EXE = DOSSIER / f"deno-{DENO_VERSION}.exe"
TRI = {"mp4": "res,ext:mp4:m4a", "webm": "res,ext:webm:webm"}  # à qualité égale, flux du bon conteneur
# titre, artiste et album d'un son ; ni l'adresse du lien, ni la description (trop longue, elle ferait échouer la commande sous Windows)
TITRES = ["--embed-metadata", *(option for champ in ("description", "synopsis", "comment", "purl")
                                for option in ("--parse-metadata", f":(?P<meta_{champ}>)"))]
PROGRESSION = "download:fily %(progress.downloaded_bytes)s %(progress.total_bytes)s %(progress.total_bytes_estimate)s"

ANALYSES = {}       # url -> (instant, JSON de yt-dlp) : l'analyse du lien collé, reprise par le téléchargement
MAX_ANALYSES = 50   # les plus récentes seulement (environ 0,5 Mo chacune)
VALIDITE = 3600     # secondes : ensuite les adresses données par le site ont pu expirer

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par telechargement.nom
from .yt_dlp_exe import yt_dlp_exe  # noqa: E402,F401
from .deno_exe import deno_exe  # noqa: E402,F401
from .moteur_js import moteur_js  # noqa: E402,F401
from .mettre_a_jour_outil import mettre_a_jour_outil  # noqa: E402,F401
from .valider_lien import valider_lien  # noqa: E402,F401
from ._message_erreur import _message_erreur  # noqa: E402,F401
from .infos import infos  # noqa: E402,F401
from .telecharger import telecharger  # noqa: E402,F401
