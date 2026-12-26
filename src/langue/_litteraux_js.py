import re

_MOT = re.compile(r"[\w$]+")
_AVANT_REGEX = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "else"}


def _litteraux_js(source, i=0, imbrique=False):
    """Les textes d'un script : ([(début, fin, textes imbriqués)], fin de lecture). début et fin entourent le contenu, sans ses
    guillemets ; les imbriqués sont ceux des ${…} d'un gabarit, qui se traduit d'abord en entier. Les commentaires et les
    expressions régulières sont sautés."""
    trouves, avant, profondeur = [], "", 0
    while i < len(source):
        c = source[i]
        if c.isspace():
            i += 1
        elif source.startswith("//", i):
            i = source.find("\n", i) if "\n" in source[i:] else len(source)
        elif source.startswith("/*", i):
            i = source.index("*/", i) + 2
        elif c in "\"'":
            fin = i + 1
            while source[fin] != c:
                fin += 2 if source[fin] == "\\" else 1
            trouves.append((i + 1, fin, []))
            i, avant = fin + 1, c
        elif c == "`":
            fin, dedans = i + 1, []
            while source[fin] != "`":
                if source.startswith("${", fin):
                    autres, fin = _litteraux_js(source, fin + 2, True)
                    dedans += autres
                else:
                    fin += 2 if source[fin] == "\\" else 1
            trouves.append((i + 1, fin, dedans))
            i, avant = fin + 1, c
        elif c == "/" and (not avant or avant in _AVANT_REGEX or avant[-1] in "(,=:[!&|?{};+-*%<>~^"):
            fin, classe = i + 1, False
            while source[fin] != "/" or classe:
                classe = {"[": True, "]": False}.get(source[fin], classe)
                fin += 2 if source[fin] == "\\" else 1
            options = _MOT.match(source, fin + 1)
            i, avant = options.end() if options else fin + 1, ")"   # une valeur : le / suivant divise
        elif m := _MOT.match(source, i):
            i, avant = m.end(), m[0]
        else:
            if imbrique and c == "}" and not profondeur:
                return trouves, i + 1
            profondeur += (c == "{") - (c == "}")
            i, avant = i + 1, c
    return trouves, i
