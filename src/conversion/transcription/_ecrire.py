import html


def _ecrire(lignes, cible):
    """Le contenu d'un fichier SRT, VTT ou TXT. Un texte long est coupé en deux lignes, près du milieu."""
    def temps(secondes, virgule):
        ms = round(secondes * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{virgule}{ms % 1000:03}"

    def deux_lignes(texte):
        if len(texte) <= 42 or "\n" in texte:
            return texte
        espaces = [i for i, c in enumerate(texte) if c == " "]
        milieu = min(espaces, key=lambda i: abs(i - len(texte) / 2), default=None)
        return texte if milieu is None else f"{texte[:milieu]}\n{texte[milieu + 1:]}"

    if cible == "txt":
        return "\n".join(" ".join(ligne["texte"].split()) for ligne in lignes) + "\n"
    blocs = []
    for i, ligne in enumerate(lignes, 1):
        # ni ligne vide (elle finirait le sous-titre), ni flèche (elle passerait pour un temps)
        texte = deux_lignes("\n".join(" ".join(t.split()) for t in ligne["texte"].replace("-->", "→").splitlines() if t.strip()))
        if cible == "vtt":
            blocs.append(f"{temps(ligne['debut'], '.')} --> {temps(ligne['fin'], '.')}\n{html.escape(texte, quote=False)}")
        else:
            blocs.append(f"{i}\n{temps(ligne['debut'], ',')} --> {temps(ligne['fin'], ',')}\n{texte}")
    return ("WEBVTT\n\n" if cible == "vtt" else "") + "\n\n".join(blocs) + "\n"
