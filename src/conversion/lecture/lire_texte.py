import json
import shutil

from conversion import lecture, pdf


def lire_texte(source, dossier, progression, langue):
    """Lit chaque page d'un PDF (une image y a été mise en page avant). Renvoie un fichier JSON : [{texte, rangees}],
    rangees étant les places de 0 à 1 dans la page, ou null si la page avait déjà son texte."""
    images = dossier / "pages"
    images.mkdir()
    doc = pdf._ouvrir(source)
    try:
        textes, tailles = pdf._texte_des_pages(doc, lambda p: progression(p * 0.1)), {}
        for i, texte in enumerate(textes):
            progression(0.1 + 0.4 * i / len(textes))
            if sum(c.isalnum() for c in texte) >= lecture.DEJA_LISIBLE:
                continue
            with pdf.VERROU:
                cote = max(doc.get_page_size(i))
            image = pdf._image(doc, i, cote=min(lecture.COTE_MAX, max(1500, cote * lecture.DPI / 72))).convert("L")
            tailles[f"{i:05}"] = image.size
            image.save(images / f"{i:05}.png", compress_level=1)
    finally:
        pdf._fermer(doc)
    lues = 0

    def page_lue():
        nonlocal lues
        lues += 1
        progression(0.5 + 0.5 * lues / len(tailles))

    lu = lecture._reconnaitre(images, langue, page_lue) if tailles else {}
    pages = []
    for i, texte in enumerate(textes):
        taille = tailles.get(f"{i:05}")
        if not taille:
            pages.append({"texte": texte, "rangees": None})
            continue
        l, h = taille
        rangees = [[(b[0] / l, b[1] / h, b[2] / l, b[3] / h, b[4]) for b in rangee] for rangee in lecture._en_rangees(lu.get(f"{i:05}", []))]
        pages.append({"texte": "\n".join("  ".join(b[4] for b in rangee) for rangee in rangees), "rangees": rangees})
    shutil.rmtree(images)
    sortie = dossier / "lecture.json"
    sortie.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    return sortie
