from docx.oxml.ns import qn


def _genre_liste(paragraphe, style):
    """"ol" (numérotée), "ul" (à puces) ou None pour un paragraphe Word : son style le dit, sinon sa numérotation, dont
    le format est rangé dans une autre partie du document."""
    if "number" in style or "numéro" in style:
        return "ol"
    pr = paragraphe._p.pPr
    num = pr.numPr if pr is not None else None
    if num is None or num.numId is None or not num.numId.val:   # 0 : numérotation retirée
        return "ul" if "list bullet" in style or "liste à puces" in style else None
    niveau = str(num.ilvl.val if num.ilvl is not None else 0)
    racine = paragraphe.part.numbering_part.element
    abstrait = next((n.find(qn("w:abstractNumId")).get(qn("w:val")) for n in racine.findall(qn("w:num"))
                     if n.get(qn("w:numId")) == str(num.numId.val)), None)
    for liste in racine.findall(qn("w:abstractNum")):
        if liste.get(qn("w:abstractNumId")) == abstrait:
            for n in liste.findall(qn("w:lvl")):
                if n.get(qn("w:ilvl")) == niveau and n.find(qn("w:numFmt")) is not None:
                    return "ul" if n.find(qn("w:numFmt")).get(qn("w:val")) == "bullet" else "ol"
    return "ul"
