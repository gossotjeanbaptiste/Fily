from conversion import lecture


def _reconnaitre(dossier, langue, page_lue):
    """Lit les images .png de dossier. Renvoie {nom sans extension: [lignes]}, une ligne étant la liste de ses mots
    (x, y, largeur, hauteur, texte), en pixels."""
    lecture._powershell("-Dossier", str(dossier), "-Langue", langue, page_lue=page_lue)
    pages = {}
    for fichier in dossier.glob("*.txt"):
        lignes = [[]]
        for ligne in fichier.read_text(encoding="utf-8").split("\n"):
            if ligne:
                *place, mot = ligne.split("\t", 4)
                lignes[-1].append((*map(int, place), mot))
            else:
                lignes.append([])
        pages[fichier.stem] = [ligne for ligne in lignes if ligne]
    return pages
