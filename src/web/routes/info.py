import os

from flask import jsonify

import formats
import parametres
import web
from conversion import unreal
from version import __version__


def info():
    # unreal : la partie Unreal est facultative à l'installation ; sans elle, l'interface masque sa page
    return jsonify(version=__version__, formats=formats.catalogue(), unreal=unreal.fily_unreal_exe() is not None,
                   limite=parametres.limite(), coeurs=parametres.coeurs(), total=os.cpu_count() or 2,
                   travail=str(web.TRAVAIL))   # dossier temporaire, montré sous chaque liste   # taille maximale par fichier (None : désactivée)
