from conversion import documents


def ecrire_markdown(fragment, titre, sortie):
    lecteur = documents._HtmlVersMarkdown()
    lecteur.feed(fragment)
    lecteur.close()
    sortie.write_text(lecteur.resultat(), encoding="utf-8")
