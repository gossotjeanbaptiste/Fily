import csv


def _ressemble_csv(texte):
    """Au moins deux lignes avec le même nombre de champs (virgule, point-virgule, tabulation ou barre), en comptant
    comme un tableur : une virgule entre guillemets (« "Dupont, Jean" ») ne sépare pas deux champs."""
    lignes = [l for l in texte.splitlines()[:20] if l.strip()]
    if len(lignes) < 2:
        return False
    try:
        dialecte = csv.Sniffer().sniff("\n".join(lignes), delimiters=",;\t|")
    except csv.Error:
        return False
    if dialecte.delimiter == "|" and lignes[0].lstrip().startswith("|"):  # tableau Markdown
        return False
    entieres = lignes if len(lignes) < 20 else lignes[:-1]  # la dernière ligne d'un échantillon peut être coupée
    champs = {len(r) for r in csv.reader(entieres, dialecte)}
    return len(champs) == 1 and champs.pop() >= 2
