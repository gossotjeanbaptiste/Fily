from flask import send_from_directory

import fily


def fichier_statique(nom):
    # max_age=0 : revérifié à chaque chargement (sinon, après une mise à jour, le navigateur garde l'ancien JS)
    return send_from_directory(fily.WEB / "static", nom, max_age=0)
