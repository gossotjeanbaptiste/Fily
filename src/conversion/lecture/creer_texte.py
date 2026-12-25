import json

import conversion
from conversion import documents, lecture


def creer_texte(source, dossier, progression, lu, textes, cible, titre):
    """Fichier fait du texte lu, corrigé page par page (textes) : txt, docx, ou le PDF d'origine avec ce texte par-dessus,
    invisible. lu : le JSON de lire_texte. Renvoie le chemin produit."""
    sortie = dossier / f"resultat.{cible}"
    if cible != "pdf":
        texte = "\n\n".join(t.strip("\n") for t in textes if t.strip())
        if cible == "txt":
            sortie.write_text(texte, encoding="utf-8")
        else:
            documents.ecrire_docx(documents._en_html(texte, "txt"), titre, sortie)
        return sortie
    from pypdf import PdfWriter
    pages = json.loads(lu.read_text(encoding="utf-8"))
    try:
        neuf = PdfWriter(clone_from=str(source))
        for i, (page, lue, texte) in enumerate(zip(neuf.pages, pages, textes, strict=True)):
            progression(i / len(pages))
            if lue["rangees"] is not None and texte.strip():
                lecture._poser_texte(page, lecture._aligner(lue["rangees"], texte))
        neuf.write(str(sortie))
    except (conversion.ErreurConversion, MemoryError, OSError):
        raise
    except Exception as e:   # pypdf lève de tout sur un PDF bancal
        raise conversion.ErreurConversion("Ce PDF est abîmé : Fily ne peut pas y ajouter le texte. Essayez Word ou Texte.") from e
    return sortie
