from conversion import documents


def _lire_html(source):
    """Page HTML -> (morceau de HTML du corps, titre), voir _nettoyer_html."""
    fragment, titre = documents._nettoyer_html(documents._lire_texte(source))
    return fragment, titre or source.stem
