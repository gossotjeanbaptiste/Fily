import html

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph


def _lire_docx(source):
    """Document Word -> (morceau de HTML, titre) : titres, paragraphes, listes, gras, italique, liens et tableaux,
    dans l'ordre du document. Le style Word de chaque paragraphe dit ce qu'il est (Titre 1, Liste à puces…)."""
    doc = docx.Document(source)
    morceaux, liste, titre = [], None, None

    def texte(p):
        out = []
        for bout in p.iter_inner_content():
            if hasattr(bout, "address"):   # lien
                out.append(f'<a href="{html.escape(bout.address or "")}">{html.escape(bout.text)}</a>')
                continue
            t = html.escape(bout.text).replace("\n", "<br>")
            if t and bout.italic:
                t = f"<em>{t}</em>"
            if t and bout.bold:
                t = f"<strong>{t}</strong>"
            out.append(t)
        return "".join(out)

    for bloc in doc.iter_inner_content():
        if isinstance(bloc, Paragraph):
            style = (bloc.style.name if bloc.style is not None else "").lower()
            numerote = bloc._p.pPr is not None and bloc._p.pPr.numPr is not None
            genre = "ol" if "number" in style or "numéro" in style else "ul" if ("list" in style or "liste" in style or numerote) else None
            if genre != liste:
                if liste:
                    morceaux.append(f"</{liste}>")
                if genre:
                    morceaux.append(f"<{genre}>")
                liste = genre
            contenu = texte(bloc)
            if genre:
                morceaux.append(f"<li>{contenu}</li>")
            elif not contenu.strip():
                continue
            elif style == "title" or style == "titre":
                morceaux.append(f"<h1>{contenu}</h1>")
                titre = titre or bloc.text
            elif style.startswith(("heading ", "titre ")) and style.split()[-1].isdigit():
                n = min(int(style.split()[-1]), 6)
                morceaux.append(f"<h{n}>{contenu}</h{n}>")
                titre = titre or (bloc.text if n == 1 else None)
            elif "quote" in style or "citation" in style:
                morceaux.append(f"<blockquote><p>{contenu}</p></blockquote>")
            else:
                morceaux.append(f"<p>{contenu}</p>")
        elif isinstance(bloc, Table):
            if liste:
                morceaux.append(f"</{liste}>")
                liste = None
            lignes = []
            for i, rang in enumerate(bloc.rows):
                balise = "th" if i == 0 else "td"
                lignes.append("<tr>" + "".join(f"<{balise}>{html.escape(c.text)}</{balise}>" for c in rang.cells) + "</tr>")
            morceaux.append("<table>" + "".join(lignes) + "</table>")
    if liste:
        morceaux.append(f"</{liste}>")
    return "\n".join(morceaux), titre or source.stem
