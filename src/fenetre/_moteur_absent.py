import webbrowser

import fenetre


def _moteur_absent(url):
    """WebView2 est là mais ne démarre pas (abîmé, ou encore occupé par un Fily qui se ferme) : navigateur, pas de fenêtre vide."""
    f, fenetre.ETAT["fenetre"], fenetre.ETAT["poignee"] = fenetre.ETAT["fenetre"], None, None
    f.hide()
    webbrowser.open(url)
