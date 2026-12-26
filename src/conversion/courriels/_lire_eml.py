from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime

import conversion
import langue


def _lire_eml(source):
    """E-mail .eml -> dict : sujet, de, a, cc, date (datetime ou None), html ou texte (le corps), pieces (noms)."""
    try:
        with open(source, "rb") as f:
            m = BytesParser(policy=policy.default).parse(f)
        corps = {genre: m.get_body((genre,)) for genre in ("html", "plain")}
        contenu = {genre: _contenu(partie) for genre, partie in corps.items() if partie is not None}
    except Exception as e:
        raise conversion.ErreurConversion("E-mail illisible.") from e
    try:
        date = parsedate_to_datetime(m["date"]) if m["date"] else None
    except (TypeError, ValueError):
        date = None
    return {"sujet": str(m["subject"] or ""), "de": str(m["from"] or ""), "a": str(m["to"] or ""), "cc": str(m["cc"] or ""),
            "date": date, "html": contenu.get("html"), "texte": contenu.get("plain"),
            "pieces": [p.get_filename() or langue.message("sans nom") for p in m.iter_attachments()]}


def _contenu(partie):
    try:
        return partie.get_content()
    except LookupError:   # jeu de caractères inconnu de Python : lu en Windows-1252
        return (partie.get_payload(decode=True) or b"").decode("cp1252", errors="replace")
