from flask import render_template

import langue


def accueil():
    """La page de Fily : index.html assemble les pages de templates/pages/ (une par onglet)."""
    return langue.page(render_template("index.html"))
