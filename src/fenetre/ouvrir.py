import parametres


def ouvrir(icone):
    """Affiche la fenêtre préparée. Reste là jusqu'à sa vraie fermeture (à appeler dans le fil principal)."""
    import webview
    # private_mode=False : les choix gardés par la page (menu réduit, favoris) restent d'une fois sur l'autre
    webview.start(private_mode=False, storage_path=str(parametres.FICHIER.with_name("fenetre")), icon=str(icone))
