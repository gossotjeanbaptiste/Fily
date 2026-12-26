import html

import langue
from conversion import documents


def _en_fragment(courriel):
    """E-mail lu -> (morceau de HTML, titre) : sujet en titre, en-têtes, pièces jointes, puis le corps (son HTML
    nettoyé, sinon son texte)."""
    titre = courriel["sujet"] or langue.message("E-mail sans sujet")
    date = courriel["date"]
    try:   # à l'heure de ce PC, comme dans un logiciel de messagerie
        date = date.astimezone() if date else None
    except (OSError, OverflowError, ValueError):   # date absurde (avant 1970) : telle quelle
        pass
    date = date.strftime("%d/%m/%Y %H:%M") if date else ""
    lignes = [(etiquette, valeur) for etiquette, valeur in (("De", courriel["de"]), ("À", courriel["a"]),
                                                               ("Cc", courriel["cc"]), ("Date", date)) if valeur]
    entetes = "<br>".join(f"<strong>{langue.message(f'{e} :')}</strong> {html.escape(v)}" for e, v in lignes)
    pieces = (f"<p><strong>{langue.message('Pièces jointes (non converties) :')}</strong> {html.escape(', '.join(courriel['pieces']))}</p>"
              if courriel["pieces"] else "")
    if courriel["html"]:
        corps = documents._nettoyer_html(courriel["html"])[0]
    else:
        corps = documents._en_html(courriel["texte"] or "", "txt")
    return f"<h1>{html.escape(titre)}</h1>\n<p>{entetes}</p>\n{pieces}\n<hr>\n{corps}", titre
