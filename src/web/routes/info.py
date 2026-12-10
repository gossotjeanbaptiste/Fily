from flask import jsonify

import formats
from version import __version__


def info():
    return jsonify(version=__version__, formats=formats.catalogue())
