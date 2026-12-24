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
    threading.Timer(0.8, webbrowser.open, [fily.URL]).start()
    web.creer_app().run(host=fily.HOTE, port=fily.PORT, threaded=True)
    return 0
