"""Démarrage de Fily : serveur sur 127.0.0.1 puis ouverture de la fenêtre (ou du navigateur).

Organisation du code (src/ : un dossier par sujet, une fonction par fichier) :
    fily/          démarrage (ce paquet)
    formats/       familles de formats, extensions, cibles possibles
    detection/     vrai format d'un fichier d'après son contenu (jamais d'après l'extension)
    conversion/    conversions, un sous-dossier par famille : images/, media/ (ffmpeg), donnees/, documents/…
    mise_a_jour/   mise à jour automatique depuis les versions publiées sur GitHub
    langue/        Fily en anglais : pages, scripts et messages traduits à la sortie
    parametres/    réglages gardés sur ce PC
    telechargement/ vidéo ou son depuis un lien (yt-dlp)
    fenetre/       fenêtre de Fily (WebView2), sinon le navigateur
    icone_tache/   icône près de l'horloge (Ouvrir, Quitter)
    web/           serveur Flask local : creer_app, routes/ (une route par fichier)
Les fichiers de l'interface (HTML, CSS, JavaScript, polices) sont dans web/ à la racine du projet.
"""
import sys
from pathlib import Path

import parametres

RACINE = Path(__file__).resolve().parents[2]       # racine du projet (fily.py, le lanceur) ; ici src/fily/
ICI = Path(getattr(sys, "_MEIPASS", RACINE))       # version installée : dossier de PyInstaller
WEB = ICI / "web"                                  # templates/ et static/ de l'interface

HOTE, PORT = "127.0.0.1", 47815                    # 127.0.0.1 = joignable uniquement depuis ce PC
URL = f"http://{HOTE}:{PORT}/"
JOURNAL = parametres.FICHIER.with_name("journal.txt")   # erreurs, gardées sur ce PC (_ouvrir_journal)
NOM_VERROU = "Local\\Fily"                         # verrou Windows nommé (deja_lancee)
VERROU = {"poignee": None}                         # verrou Windows « Local\\Fily » (deja_lancee), gardé jusqu'à la fin

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par fily.nom
from .deja_lancee import deja_lancee  # noqa: E402,F401
from ._ouvrir_journal import _ouvrir_journal  # noqa: E402,F401
from .main import main  # noqa: E402,F401
