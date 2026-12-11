import html
import re

from conversion import documents


def _lire_html(source):
    """Page HTML -> (morceau de HTML du corps, titre). Scripts, styles et commentaires sont retirés :
    seul le contenu sert, et rien ne s'exécute ni ne se charge."""
    page = documents._lire_texte(source)
    titre = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I) or re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S | re.I)
    corps = re.search(r"<body[^>]*>(.*)</body>", page, re.S | re.I)
    fragment = corps[1] if corps else page
    fragment = re.sub(r"<!--.*?-->|<(script|style|noscript|template|head)\b.*?</\1\s*>", "", fragment, flags=re.S | re.I)
    texte_titre = html.unescape(re.sub(r"<[^>]+>|\s+", " ", titre[1])).strip() if titre else ""
    return fragment, texte_titre or source.stem
