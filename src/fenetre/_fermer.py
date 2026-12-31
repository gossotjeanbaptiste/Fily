import icone_tache


def _fermer(formulaire, evenement):
    """La croix cache la fenêtre, sans couper les travaux : Fily reste près de l'horloge. Windows qui s'éteint, ou une
    icône absente (plus rien ne permettrait de quitter), ferment pour de bon."""
    if str(evenement.CloseReason) == "UserClosing" and icone_tache.ICONE["objet"]:
        evenement.Cancel = True
        formulaire.Hide()
