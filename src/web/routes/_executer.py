import logging
import shutil
from pathlib import Path

import conversion
import web
from conversion import allegement, filigrane, infos, lecture, media, pdf, retouche, transcription


def _executer(tache, source, cible, dossier):
    """Conversion en arrière-plan ; l'état est lu par la route /api/job/<id>."""
    def avancer(p):
        if tache.get("abandon"):   # retiré de la liste : on arrête là (ffmpeg compris)
            raise conversion.ErreurConversion("Retiré de la liste.")
        tache.update(progress=None if p is None else round(p, 3))

    try:
        with web._tour(tache):
            if tache.get("page") == "alleger":
                tache["out"], tache["bilan"] = allegement.alleger(source, dossier, avancer, **tache["reglages"])
                if tache["bilan"]["intacte"]:   # rien n'a changé : son nom non plus
                    tache["name"] = tache["name"].replace("-allege.", ".")
            elif tache.get("page") == "pdf":   # source : le dossier des PDF à assembler
                tache["out"] = pdf.assembler_pdf(dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "filigrane":   # source : le dossier des fichiers à marquer
                tache["out"] = filigrane.creer_filigranes(dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "retoucher":
                tache["out"] = retouche.retoucher(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "couper":
                tache["out"] = media.couper_media(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "assembler":   # source : le dossier des vidéos à assembler
                tache["out"] = media.assembler_media(dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "infos":
                tache["out"] = infos.retirer_infos(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "lecture":
                tache["out"] = lecture.lire_texte(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "texte":
                tache["out"] = lecture.creer_texte(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "ecoute":
                tache["out"] = transcription.transcrire(source, dossier, avancer, **tache["reglages"])
            elif tache.get("page") == "sous-titres":
                tache["out"] = transcription.creer_sous_titres(source, dossier, avancer, **tache["reglages"])
            else:
                tache["out"] = conversion.convertir(source, cible, dossier, avancer, lambda champs: tache.update(laisses=champs), **tache.get("reglages", {}))
        # vraie extension du résultat : un .zip pour un PDF de plusieurs pages, selon le contenu pour un asset Unreal
        tache["name"] = Path(tache["name"]).stem + tache["out"].suffix
        tache.update(status="done", progress=1.0, size=tache["out"].stat().st_size)
    except Exception as e:  # même un bug inattendu : message lisible plutôt qu'une conversion figée
        if not tache.get("abandon"):
            logging.getLogger("fily").warning("Conversion vers %s", cible, exc_info=True)
        tache.update(status="error", error=web._message_erreur(e, "Erreur inattendue pendant la conversion."))
    finally:
        if tache.get("out") != source:  # extension corrigée : la source est le résultat
            shutil.rmtree(source, ignore_errors=True) if source.is_dir() else source.unlink(missing_ok=True)
        web._prevenir_fin(tache)
        if tache.get("abandon"):   # retiré de la liste pendant le travail
            web._effacer_tache(dossier)
