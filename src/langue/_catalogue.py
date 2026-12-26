import functools

import fily


@functools.cache
def _catalogue(nom):
    """{texte français: texte anglais} d'un catalogue."""
    blocs = (fily.WEB / "langues" / "en" / f"{nom}.txt").read_text(encoding="utf-8").strip().split("\n\n")
    return dict(bloc.split("\n") for bloc in blocs)   # une entrée bancale fait échouer les tests, pas une page
