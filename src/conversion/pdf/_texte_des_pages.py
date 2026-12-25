from conversion import pdf


def _texte_des_pages(doc, progression):
    """Texte de chaque page, dans l'ordre (lignes séparées par \n)."""
    textes = []
    for i in range(len(doc)):
        progression(i / len(doc))
        with pdf.VERROU:
            texte = doc[i].get_textpage().get_text_bounded()
        textes.append(texte.replace("\r\n", "\n").replace("\r", "\n").strip())
    return textes
