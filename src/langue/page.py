import functools

import langue


def page(html):
    """Une page rendue, dans la langue choisie."""
    return _traduite(html) if langue.courante() == "en" else html


@functools.lru_cache(maxsize=8)
def _traduite(html):
    bouts, fait = [], 0
    for debut, fin in sorted(langue._morceaux_html(html)):
        if debut >= fait:   # sinon : attribut d'un lien déjà traduit avec sa phrase
            bouts += [html[fait:debut], langue._anglais("pages", " ".join(html[debut:fin].split()))]
            fait = fin
    return "".join([*bouts, html[fait:]]).replace('<html lang="fr">', '<html lang="en">', 1)
