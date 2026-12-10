from flask import send_from_directory

import fily


def accueil():
    return send_from_directory(fily.WEB / "templates", "index.html")
