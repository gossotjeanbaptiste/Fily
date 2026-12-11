from pathlib import Path

from flask import request

import web
from conversion import unreal


def _preparer_unreal(source, tache):
    """Range à côté de l'asset ses morceaux (.uexp, .ubulk, .uptnl, renommés comme lui) et le .usmap du jeu,
    et note la version d'Unreal choisie. Renvoie un message d'erreur, ou None."""
    for f in request.files.getlist("compagnons"):
        ext = Path(f.filename or "").suffix.lower()
        if ext not in unreal.COMPAGNONS:
            return f"Fichier joint non pris en charge : {f.filename}."
        web._poser(f, source.with_suffix(ext))
    jeu = request.form.get("jeu", "") or unreal.JEU_PAR_DEFAUT
    if not unreal.JEU_VALIDE.fullmatch(jeu):
        return "Version d'Unreal inconnue."
    tache["reglages"] = {"jeu": jeu}
    usmap = request.files.get("usmap")
    if usmap and usmap.filename:
        chemin = source.parent / "jeu.usmap"   # hors du nom de l'asset : fily-unreal ne le prend pas pour un morceau
        web._poser(usmap, chemin)
        with open(chemin, "rb") as lu:
            if lu.read(2) != unreal.SIGNATURE_USMAP:
                return "Ce fichier n'est pas un .usmap."
        tache["reglages"]["usmap"] = chemin
    return None
