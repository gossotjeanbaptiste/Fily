import shutil
from pathlib import Path

import conversion
from conversion import unreal


def convertir_unreal(source, dossier, jeu=None, usmap=None):
    """Exporte l'asset source (ses .uexp/.ubulk à côté, même nom) selon son contenu ; renvoie le fichier produit,
    ou une archive ZIP si l'asset en donne plusieurs (tableau de textures)."""
    source, dossier = Path(source), Path(dossier)
    sortie = dossier / "export"
    arguments = [str(source.parent), source.name, str(sortie), "--jeu", jeu or unreal.JEU_PAR_DEFAUT]
    if usmap:
        arguments += ["--usmap", str(usmap)]
    reponse = unreal.lancer_outil(arguments)
    if reponse.get("erreur"):
        raise conversion.ErreurConversion(reponse["erreur"])
    fichiers = [Path(f) for f in reponse.get("fichiers", []) if Path(f).is_file()]
    if not fichiers:
        raise conversion.ErreurConversion("L'asset Unreal n'a produit aucun fichier.")
    if len(fichiers) == 1:
        resultat = dossier / f"{source.stem}{fichiers[0].suffix.lower()}"
        shutil.move(fichiers[0], resultat)
    else:
        lot = dossier / f"{source.stem}-fichiers"
        lot.mkdir()
        for f in fichiers:
            shutil.move(f, lot / f.name)
        resultat = Path(shutil.make_archive(str(lot), "zip", lot))
    shutil.rmtree(sortie, ignore_errors=True)
    return resultat
