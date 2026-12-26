import functools
import re

import langue


@functools.cache
def _gabarits(nom):
    """Les textes à variables d'un catalogue ({0}, {1}…) : [(expression régulière du français, anglais)], du texte fixe le plus long au plus court."""
    a_trous = [(fr, en) for fr, en in langue._catalogue(nom).items() if "{0}" in fr]
    a_trous.sort(key=lambda paire: -len(re.sub(r"\{\d\}", "", paire[0])))
    return [(re.compile("".join(f"(?P<v{b[1]}>.*?)" if re.fullmatch(r"\{\d\}", b) else re.escape(b) for b in re.split(r"(\{\d\})", fr)), re.S), en) for fr, en in a_trous]
