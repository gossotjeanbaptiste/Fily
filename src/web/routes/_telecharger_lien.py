import conversion
import detection
import telechargement
import web


def _telecharger_lien(tache, url, cible, hauteur, fps, dossier):
    """Téléchargement en arrière-plan. Une fois fini, la tâche porte aussi la description du fichier (detected),
    pour que l'interface puisse le reconvertir comme n'importe quel fichier déposé."""
    try:
        with web._tour(tache):
            out = telechargement.telecharger(url, cible, hauteur, fps, dossier,
                                             lambda p: tache.update(progress=None if p is None else round(p, 3)))
        decrit = web._decrire(detection.detecter_fichier(out, out.name), tache["name"])
        tache.update(out=out, size=out.stat().st_size, detected=decrit)
        tache.update(status="done", progress=1.0)
    except conversion.ErreurConversion as e:
        tache.update(status="error", error=str(e))
    except Exception:  # bug inattendu : message lisible plutôt qu'un téléchargement figé
        tache.update(status="error", error="Erreur inattendue pendant le téléchargement.")
    web._prevenir_fin(tache)
    if tache.get("abandon"):   # retiré de la liste pendant le téléchargement
        web._effacer_tache(dossier)
