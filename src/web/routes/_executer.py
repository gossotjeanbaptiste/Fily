import conversion


def _executer(tache, source, cible, dossier):
    """Conversion en arrière-plan ; l'état est lu par la route /api/job/<id>."""
    try:
        tache["out"] = conversion.convertir(source, cible, dossier, lambda p: tache.update(progress=round(p, 3)))
        tache.update(status="done", progress=1.0, size=tache["out"].stat().st_size)
    except conversion.ErreurConversion as e:
        tache.update(status="error", error=str(e))
    except Exception:  # bug inattendu : message lisible plutôt qu'une conversion figée
        tache.update(status="error", error="Erreur inattendue pendant la conversion.")
    finally:
        if tache.get("out") != source:  # extension corrigée : la source est le résultat
            source.unlink(missing_ok=True)
