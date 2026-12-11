import icone_tache


def arreter():
    """Retire l'icône tout de suite : sans visible = False, elle resterait jusqu'au survol de la souris
    (stop() ne fait que poster un message, que os._exit devancerait)."""
    icone, icone_tache.ICONE["objet"] = icone_tache.ICONE["objet"], None
    if icone is None:
        return
    for action in (lambda: setattr(icone, "visible", False), icone.stop):
        try:
            action()
        except Exception:
            pass
