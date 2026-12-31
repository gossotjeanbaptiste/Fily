import os
import sys
import threading
import webbrowser

import fily


def main():
    """Lance Fily, ou ouvre simplement l'onglet si Fily tourne déjà."""
    if fily.deja_lancee():
        webbrowser.open(fily.URL)
        return 0
    if sys.stdout is None:  # exécutable sans console : Flask/werkzeug écrivent sur stdout
        sys.stdout = sys.stderr = open(os.devnull, "w")
    fily._ouvrir_journal()
    import icone_tache
    icone_tache.demarrer(fily.URL, fily.WEB / "static" / "img" / "favicon.ico")  # près de l'horloge : Fily tourne, dès maintenant
    import mise_a_jour
    if mise_a_jour.au_demarrage():  # nouvelle version téléchargée la dernière fois : l'installeur relancera Fily
        icone_tache.arreter()
        return 0
    import telechargement
    telechargement.mettre_a_jour_outil()  # yt-dlp suit les changements des sites (au plus une fois par jour)
    import web
    from werkzeug.serving import make_server
    serveur = make_server(fily.HOTE, fily.PORT, web.creer_app(), threaded=True)   # écoute déjà : la page peut s'ouvrir
    threading.Thread(target=webbrowser.open, args=[fily.URL], daemon=True).start()
    serveur.serve_forever()
    return 0
