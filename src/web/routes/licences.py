from flask import send_from_directory

import fily


def licences(nom="LISEZMOI.md"):
    """Textes des licences des composants embarqués, en texte brut (lien discret de l'interface)."""
    return send_from_directory(fily.ICI / "licences", nom, mimetype="text/plain; charset=utf-8")
