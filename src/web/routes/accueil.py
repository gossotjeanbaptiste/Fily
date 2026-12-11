from flask import render_template


def accueil():
    """La page de Fily : index.html assemble les pages de templates/pages/ (une par onglet)."""
    return render_template("index.html")
