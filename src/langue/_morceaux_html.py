import re

DANS_LA_PHRASE = {"a", "b", "strong", "em", "i", "code", "kbd", "br"}   # balises qui restent dans le texte à traduire
_JETON = re.compile(r"<!--.*?-->|<(script|style|svg)\b.*?</\1>|<[^>]+>", re.S)
_ATTRIBUT = re.compile(r'(?<=\s)(?:aria-label|title|placeholder|alt)="([^"]*[^\W\d_][^"]*)"')
_VALEUR = re.compile(r'(?<=\svalue=")[^"]*')


def _morceaux_html(source):
    """Les morceaux de texte d'une page, un par phrase ou libellé : (début, fin) dans source. Une phrase garde ses balises <b>, <a>…"""
    morceaux, debut = [], 0

    def phrase(fin):
        bout = source[debut:fin]
        d, f = debut + len(bout) - len(bout.lstrip()), fin - (len(bout) - len(bout.rstrip()))
        while m := re.match(r"</\w+>\s*|<(\w+)[^>]*></\1>\s*|<(\w+)[^>]*>(?!.*</\2>)\s*", source[d:f], re.S):   # hors de la phrase : icône vide, balise restée seule
            d += m.end()
        while (m := re.search(r"\s*</(\w+)>$", source[d:f])) and f"<{m[1]}" not in source[d:f]:
            f = d + m.start()
        while (m := re.match(r"<(\w+)[^>]*>", source[d:f])) and source[d:f].find(f"</{m[1]}>") == f - d - len(m[1]) - 3:   # balise autour de tout
            d, f = d + m.end(), f - len(m[1]) - 3
        if re.search(r"[^\W\d_]", re.sub(r"<[^>]+>|&\w+;", "", source[d:f])):
            morceaux.append((d, f))

    for jeton in _JETON.finditer(source):
        nom = re.match(r"</?(\w+)", jeton[0])
        inclus = nom and nom[1].lower() in DANS_LA_PHRASE
        if not inclus:
            phrase(jeton.start())
            debut = jeton.end()
        if nom and nom[1] != "script":
            balise = jeton[0][:jeton[0].index(">")]
            for a in _ATTRIBUT.finditer(balise):
                morceaux.append((jeton.start() + a.start(1), jeton.start() + a.end(1)))
            if 'type="text"' in balise and (v := _VALEUR.search(balise)):
                morceaux.append((jeton.start() + v.start(), jeton.start() + v.end()))
    phrase(len(source))
    return morceaux
