import re

from conversion import infos


def _lire_pdf(lu):
    """Infos d'un PDF ouvert par pypdf, celles de ses commentaires comprises : {sorte: [valeurs]}."""
    trouve = {}
    commentaires = [(cle, a[cle]) for a in infos._commentaires(lu) for cle in ("/T", "/M", "/CreationDate") if cle in a]
    for cle, valeur in [*(lu.metadata or {}).items(), *commentaires]:
        texte = infos._propre(str(valeur))
        if m := re.match(r"D:(\d{4})(\d\d)?(\d\d)?(\d\d)?(\d\d)?", texte):
            texte = "-".join(filter(None, m.groups()[:3])) + (f" {m[4]}:{m[5]}" if m[5] else "")
        if texte:
            trouve.setdefault(infos.TEXTES.get(cle[1:].lower(), "titre"), []).append(texte)
    if (xmp := lu.trailer["/Root"].get("/Metadata")) is not None:
        for sorte, valeurs in infos._lire_xmp(xmp.get_object().get_data()).items():
            trouve.setdefault(sorte, []).extend(valeurs)
    return trouve
