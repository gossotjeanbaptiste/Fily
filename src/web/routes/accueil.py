from flask import render_template

import fenetre
import langue


def accueil():
    """La page de Fily : index.html assemble les pages de templates/pages/ (une par onglet)."""
    return langue.page(render_template("index.html", fenetre=fenetre.ETAT["fenetre"] is not None))
