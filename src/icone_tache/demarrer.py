import icone_tache


def demarrer(url, image):
    """Affiche l'icône dans un fil à part. Renvoie l'icône, ou None si pystray manque : Fily marche sans."""
    try:
        import pystray
        from PIL import Image
    except ImportError:
        return None
    menu = pystray.Menu(
        pystray.MenuItem("Ouvrir Fily", lambda: icone_tache.webbrowser.open(url), default=True),
        pystray.MenuItem("Quitter Fily", lambda: icone_tache.quitter()),
    )
    icone = pystray.Icon("Fily", Image.open(image), "Fily", menu)
    icone_tache.threading.Thread(target=icone.run, daemon=True).start()
    icone_tache.ICONE["objet"] = icone
    return icone
