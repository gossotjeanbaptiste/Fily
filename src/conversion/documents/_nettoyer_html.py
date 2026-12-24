import html
import re


def _nettoyer_html(page):
    """Page HTML (texte) -> (morceau de HTML du corps, titre ou ""). Scripts, styles et commentaires sont retirés :
    seul le contenu sert, et rien ne s'exécute ni ne se charge."""
    titre = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I) or re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S | re.I)
    corps = re.search(r"<body[^>]*>(.*)</body>", page, re.S | re.I)
    fragment = corps[1] if corps else page
    fragment = re.sub(r"<!--.*?-->|<(script|style|noscript|template|head)\b.*?</\1\s*>", "", fragment, flags=re.S | re.I)
    # <meta> peut renvoyer vers un site dès l'ouverture : balise sans effet à la place (la retirer pourrait en recoller une autre)
    fragment = re.sub(r"<meta\b", "<wbr", fragment, flags=re.I)
    return fragment, html.unescape(re.sub(r"<[^>]+>|\s+", " ", titre[1])).strip() if titre else ""
