import os

from flask import jsonify

import formats
import parametres
import telechargement
import web
from conversion import unreal
from version import __version__


def info():
    # limite : taille maximale par fichier (None : désactivée)
    # unreal : la partie Unreal est facultative à l'installation ; sans elle, l'interface masque sa page
    # moteur : faux tant que le premier lien n'a pas récupéré Deno ; la page prévient de l'attente
    return jsonify(version=__version__, formats=formats.catalogue(), unreal=unreal.fily_unreal_exe() is not None,
                   limite=parametres.limite(), coeurs=parametres.coeurs(), total=os.cpu_count() or 2,
                   moteur=telechargement.DENO_EXE.exists(),
                   travail=str(web.TRAVAIL))   # dossier temporaire, montré sous chaque liste
