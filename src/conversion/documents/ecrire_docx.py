from conversion import documents


def ecrire_docx(fragment, titre, sortie):
    from docx import Document
    doc = Document()
    doc.core_properties.title = titre
    lecteur = documents._HtmlVersDocx(doc)
    lecteur.feed(documents._images_en_texte(fragment))
    lecteur.close()
    doc.save(sortie)
