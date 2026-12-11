from flask import jsonify

import formats
import parametres
from conversion import unreal
from version import __version__


def info():
    # unreal : la partie Unreal est facultative à l'installation ; sans elle, l'interface masque sa page
    return jsonify(version=__version__, formats=formats.catalogue(), unreal=unreal.fily_unreal_exe() is not None,
                   limite=parametres.limite())   # taille maximale par fichier (None : désactivée)
