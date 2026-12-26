import functools

import langue


@functools.lru_cache(maxsize=64)
def script(source):
    """Un fichier JavaScript, en anglais : ses textes et ses gabarits (`${n} pages`, traduits en entier) changent, pas son code."""
    textes, bouts, fait = langue._catalogue("scripts"), [], 0

    def traduire(litteraux):
        nonlocal fait
        for debut, fin, dedans in litteraux:
            if (traduit := textes.get(source[debut:fin])) is not None:
                bouts.extend([source[fait:debut], traduit])
                fait = fin
            else:
                traduire(dedans)

    traduire(langue._litteraux_js(source)[0])
    return "".join([*bouts, source[fait:]])
