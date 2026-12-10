from flask import jsonify, request

import formats


def cibles_possibles():
    ext = formats.extension(request.args.get("name", ""))
    return jsonify(ext=ext, family=formats.famille(ext), targets=formats.cibles(ext))
