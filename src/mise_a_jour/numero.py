import re


def numero(v):
    """« v1.2.10 » -> (1, 2, 10) ; texte illisible -> (0,)."""
    m = re.match(r"v?(\d+(?:\.\d+)*)", str(v or "").strip())
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)
