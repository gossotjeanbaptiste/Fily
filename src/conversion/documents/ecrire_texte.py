from conversion import documents


def ecrire_texte(fragment, titre, sortie):
    lecteur = documents._HtmlVersMarkdown(brut=True)
    lecteur.feed(fragment)
    lecteur.close()
    sortie.write_text(lecteur.resultat(), encoding="utf-8")
