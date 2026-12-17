def _lien_local_seulement(uri, rel):
    """Pour xhtml2pdf : remplace toute ressource (image, police, feuille de style) par une vide ; rien ne part sur
    Internet ni vers un partage réseau. Pas "" : xhtml2pdf ignore une réponse vide et charge l'adresse d'origine."""
    return "data:,"
