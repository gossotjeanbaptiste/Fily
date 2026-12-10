from flask import send_from_directory

import fily


def fichier_statique(nom):
    return send_from_directory(fily.WEB / "static", nom)
