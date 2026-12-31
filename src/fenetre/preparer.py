import atexit
import logging

import fenetre


def preparer(url):
    """Prépare la fenêtre, à ouvrir ensuite avec ouvrir(). False si ce PC ne le permet pas : Fily ira dans le navigateur."""
    try:
        import webview
        from webview.platforms import edgechromium, winforms
        if winforms.renderer != "edgechromium":   # WebView2 absent : pywebview prendrait Internet Explorer
            return False
        import pythonnet
        from clr_loader import netfx
        for fin in (pythonnet.unload, netfx._release):   # quitter() décharge .NET alors que la fenêtre s'en sert : plantage
            atexit.unregister(fin)
        moteur = edgechromium.EdgeChrome
        pret = moteur.on_webview_ready

        def on_webview_ready(self, sender, args):
            pret(self, sender, args)
            if args.IsSuccess:
                fenetre._moteur_pret(sender)
            else:
                fenetre._moteur_absent(url)
        moteur.on_webview_ready = on_webview_ready
        # enregistrement direct dans Téléchargements, comme un navigateur : la boîte de dialogue de pywebview en saute
        moteur.on_download_starting = lambda self, sender, args: None
        large, haut = fenetre._taille()
        f = webview.create_window("Fily", url, width=large, height=haut, min_size=(420, 480), background_color="#0b0c10",
                                  text_select=True, zoomable=True)

        def montree():
            f.native.FormClosing += fenetre._fermer
            if fenetre.ETAT["fenetre"]:   # sinon : moteur absent, déjà parti dans le navigateur
                fenetre.ETAT["poignee"] = f.native.Handle.ToInt64()
            fenetre.PRETE.set()
        f.events.shown += montree
        fenetre.ETAT["fenetre"] = f
        return True
    except Exception:
        logging.getLogger("fily").warning("fenetre", exc_info=True)
        return False
