import icone_tache


def traduire():
    """Refait le menu de l'icône après un changement de langue."""
    if icone_tache.ICONE["objet"]:
        icone_tache.ICONE["objet"].update_menu()
