def _moteur_pret(moteur):
    """Rend à la page ce que pywebview coupe : clic droit (copier, coller) et raccourcis (Ctrl+F, zoom)."""
    reglages = moteur.CoreWebView2.Settings
    reglages.AreDefaultContextMenusEnabled = reglages.AreBrowserAcceleratorKeysEnabled = True
