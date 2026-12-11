import re
from html.parser import HTMLParser


class _HtmlVersMarkdown(HTMLParser):
    """HTML -> Markdown (brut=False) ou texte brut lisible (brut=True) : titres, paragraphes, listes imbriquées,
    gras, italique, code, citations, liens, images et tableaux. Le reste de la mise en page est ignoré."""

    BLOCS = {"p", "div", "section", "article", "header", "footer", "main", "nav", "aside", "figure", "dl", "dt", "dd",
             "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "table", "hr", "ul", "ol"}

    def __init__(self, brut=False):
        super().__init__(convert_charrefs=True)
        self.brut, self.piles, self.listes, self.pre, self.muet = brut, [[]], [], 0, 0
        self.liens, self.tableaux = [], []

    def _ecrire(self, t):
        self.piles[-1].append(t)

    def _bloc(self):
        self._ecrire("\n\n" if not self.listes else "\n")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style", "head", "title"):
            self.muet += 1
        elif tag in self.BLOCS and tag not in ("ul", "ol") and not (self.listes and tag in ("p", "div")):
            self._bloc()
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not self.brut:
            self._ecrire("#" * int(tag[1]) + " ")
        elif tag in ("strong", "b") and not self.brut:
            self._ecrire("**")
        elif tag in ("em", "i") and not self.brut:
            self._ecrire("*")
        elif tag == "code" and not self.pre and not self.brut:
            self._ecrire("`")
        elif tag == "pre":
            self.pre += 1
            if not self.brut:
                self._ecrire("```\n")
        elif tag == "br":
            self._ecrire("\n")
        elif tag == "hr":
            self._ecrire("" if self.brut else "---")
        elif tag in ("ul", "ol"):
            if not self.listes:   # sous-liste : chaque puce va déjà à la ligne
                self._ecrire("\n\n")
            self.listes.append([tag, 0])
        elif tag == "li" and self.listes:
            liste = self.listes[-1]
            liste[1] += 1
            # texte brut : « 1) » et « • », pour ne pas ressembler à du Markdown
            puce = (f"{liste[1]}) " if self.brut else f"{liste[1]}. ") if liste[0] == "ol" else ("• " if self.brut else "- ")
            self._ecrire("\n" + "   " * (len(self.listes) - 1) + puce)
        elif tag in ("a", "blockquote", "td", "th"):
            self.piles.append([])
            if tag == "a":
                self.liens.append(a.get("href") or "")
        elif tag == "img":
            alt = a.get("alt") or ""
            self._ecrire(alt if self.brut else f"![{alt}]({a.get('src') or ''})")
        elif tag == "table":
            self.tableaux.append([])
        elif tag == "tr" and self.tableaux:
            self.tableaux[-1].append([])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "title"):
            self.muet = max(0, self.muet - 1)
        elif tag in ("strong", "b") and not self.brut:
            self._ecrire("**")
        elif tag in ("em", "i") and not self.brut:
            self._ecrire("*")
        elif tag == "code" and not self.pre and not self.brut:
            self._ecrire("`")
        elif tag == "pre" and self.pre:
            self.pre -= 1
            if not self.brut:
                self._ecrire("\n```")
        elif tag in ("ul", "ol") and self.listes:
            self.listes.pop()
            if not self.listes:
                self._ecrire("\n\n")
        elif tag == "a" and len(self.piles) > 1 and self.liens:
            texte, href = "".join(self.piles.pop()).strip(), self.liens.pop()
            if self.brut or not href or href.startswith("#"):
                self._ecrire(texte if texte or self.brut else href)
            else:
                self._ecrire(f"[{texte or href}]({href})")
        elif tag == "blockquote" and len(self.piles) > 1:
            texte = re.sub(r"\n{3,}", "\n\n", "".join(self.piles.pop())).strip()
            self._ecrire("\n".join(("> " if not self.brut else "    ") + l if l else (">" if not self.brut else "")
                                   for l in texte.split("\n")))
        elif tag in ("td", "th") and len(self.piles) > 1:
            cellule = re.sub(r"\s+", " ", "".join(self.piles.pop())).strip()
            if self.tableaux and self.tableaux[-1]:
                self.tableaux[-1][-1].append(cellule)
        elif tag == "table" and self.tableaux:
            self._ecrire(self._tableau([l for l in self.tableaux.pop() if l]))
        if tag in self.BLOCS and tag not in ("ul", "ol") and not (self.listes and tag in ("p", "div")):
            self._bloc()

    def _tableau(self, lignes):
        if not lignes:
            return ""
        if self.brut:
            return "\n".join("\t".join(l) for l in lignes)
        n = max(len(l) for l in lignes)
        lignes = [l + [""] * (n - len(l)) for l in lignes]
        rang = lambda l: "| " + " | ".join(c.replace("|", "\\|") for c in l) + " |"   # noqa: E731
        return "\n".join([rang(lignes[0]), "|" + " --- |" * n] + [rang(l) for l in lignes[1:]])

    def handle_data(self, data):
        if self.muet:
            return
        if not self.pre:
            data = re.sub(r"\s+", " ", data)
            # dernier caractère écrit, sans tout recoller à chaque morceau (sinon lent sur un long document)
            dernier = next((m[-1] for m in reversed(self.piles[-1]) if m), "\n" if not self.piles[-1] else "")
            if dernier in ("\n", " ", ""):
                data = data.lstrip()
        self._ecrire(data)

    def resultat(self):
        while len(self.piles) > 1:   # balises jamais fermées : leur texte est gardé
            fin = self.piles.pop()
            self.piles[-1].extend(fin)
        texte = "".join(self.piles[0])
        texte = "\n".join(l.rstrip() for l in texte.split("\n"))
        return re.sub(r"\n{3,}", "\n\n", texte).strip() + "\n"
