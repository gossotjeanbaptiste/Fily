from contextlib import closing


def _noter_envoi(reponse, taches):
    """Note ces travaux enregistrés, une fois leur fichier envoyé jusqu'au bout : un redémarrage ne les perd plus."""
    flux = reponse.response

    def envoyer():
        with closing(flux):   # enregistrement annulé : le fichier est refermé, rien n'est noté
            yield from flux
        for t in taches:
            t["enregistre"] = True
    reponse.response = envoyer()
    return reponse
