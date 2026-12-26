import json
from itertools import groupby

from flask import render_template_string, send_from_directory

import fily
import langue


def licences(nom=None):
    """Page des licences (Fily et ses composants, d'après licences/composants.json), ou le texte d'une licence."""
    dossier = fily.ICI / "licences"
    if nom:
        return send_from_directory(dossier, nom, mimetype="text/plain; charset=utf-8")
    composants = json.loads((dossier / "composants.json").read_text(encoding="utf-8"))
    fily_ = next(c for c in composants if c["groupe"] == "Fily")
    autres = [c for c in composants if c["groupe"] != "Fily"]
    groupes = [(g, list(cs)) for g, cs in groupby(autres, key=lambda c: c["groupe"])]
    page = (fily.WEB / "templates" / "licences.html").read_text(encoding="utf-8")
    return langue.page(render_template_string(page, fily=fily_, groupes=groupes, total=len(autres)))
