import re
from html.parser import HTMLParser


class _HtmlVersDocx(HTMLParser):
    """Recopie le HTML produit par Markdown dans un document Word : titres, paragraphes, listes à puces et
    numérotées, gras, italique, code, blocs de code, citations, liens et tableaux."""

    def __init__(self, doc):
        super().__init__(convert_charrefs=True)
        self.doc, self.para, self.styles, self.listes = doc, None, [], []
        self.lien, self.pre, self.citation, self.tableau, self.cellule = None, False, 0, None, None
        self.exterieurs = []   # tableaux autour de celui qu'on lit : (tableau, cellule en cours)

    def handle_starttag(self, tag, attrs):
        if tag in ("tr", "td", "th") and self.cellule is not None:   # </td> facultatif en HTML
            self.handle_endtag("td")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.para = self.doc.add_heading("", int(tag[1]))
        elif tag == "p" and self.cellule is None:
            if self.para is None or self.para.text.strip() or not self.listes:  # <li><p> : garder la puce
                self.para = self.doc.add_paragraph(style="Quote" if self.citation else None)
        elif tag in ("ul", "ol"):
            self.listes.append(tag)
        elif tag == "li":
            niveau = min(len(self.listes), 3)
            style = ("List Number" if self.listes and self.listes[-1] == "ol" else "List Bullet") + (f" {niveau}" if niveau > 1 else "")
            self.para = self.doc.add_paragraph(style=style)
        elif tag == "pre":
            self.pre, self.para = True, self.doc.add_paragraph()
        elif tag == "blockquote":
            self.citation += 1
        elif tag in ("strong", "b", "em", "i", "code"):
            self.styles.append(tag)
        elif tag == "a":
            self.lien, self.texte_lien = dict(attrs).get("href"), ""
        elif tag == "br" and self.para is not None:
            self.para.add_run().add_break()
        elif tag == "table":
            self.exterieurs.append((self.tableau, self.cellule))
            self.tableau, self.cellule = [], None
        elif tag == "tr" and self.tableau is not None:
            self.tableau.append([])
        elif tag in ("td", "th") and self.tableau is not None:
            if not self.tableau:   # case sans ligne
                self.tableau.append([])
            self.cellule = ""
        elif tag == "hr":
            self.doc.add_paragraph("_" * 40)

    def handle_endtag(self, tag):
        if tag in ("ul", "ol") and self.listes:
            self.listes.pop()
        elif tag == "pre":
            self.pre, self.para = False, None
        elif tag == "blockquote":
            self.citation = max(self.citation - 1, 0)
        elif tag in ("strong", "b", "em", "i", "code") and tag in self.styles:
            self.styles.remove(tag)
        elif tag == "a":
            # l'adresse une seule fois, après tout le texte du lien (gras ou italique compris)
            if self.lien and not self.lien.startswith("#") and self.lien != self.texte_lien.strip() and self.para is not None:
                self.para.add_run(f" ({self.lien})")
            self.lien = None
        elif tag in ("td", "th") and self.cellule is not None:
            self.tableau[-1].append((self.cellule.strip(), tag == "th"))
            self.cellule = None
        elif tag == "table" and self.tableau is not None:
            if self.cellule is not None:
                self.handle_endtag("td")
            lignes = [l for l in self.tableau if l]
            self.tableau, self.cellule = self.exterieurs.pop()
            if self.cellule is None:
                self._ecrire_tableau(lignes)
            else:   # tableau dans une case : son texte y reste, une ligne par rangée
                self.cellule += "\n" + "\n".join("\t".join(texte for texte, _ in l) for l in lignes) + "\n"
        elif tag in ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.para = None

    def handle_data(self, data):
        if self.cellule is not None:
            self.cellule += data
            return
        if not self.pre:
            data = re.sub(r"\s+", " ", data)
            if not data.strip() and (self.para is None or not self.para.text):
                return
        if self.para is None:
            self.para = self.doc.add_paragraph(style="Quote" if self.citation else None)
        run = self.para.add_run(data.rstrip("\n") if self.pre else data)
        run.bold = "strong" in self.styles or "b" in self.styles
        run.italic = "em" in self.styles or "i" in self.styles
        if self.pre or "code" in self.styles:
            run.font.name = "Consolas"
        if self.lien:
            run.underline = True
            self.texte_lien += data

    def _ecrire_tableau(self, lignes):
        if not lignes:
            return
        t = self.doc.add_table(rows=len(lignes), cols=max(len(l) for l in lignes))
        t.style = "Table Grid"
        for i, ligne in enumerate(lignes):
            for j, (texte, entete) in enumerate(ligne):
                cellule = t.cell(i, j)
                cellule.text = texte
                if entete:
                    for run in cellule.paragraphs[0].runs:
                        run.bold = True
