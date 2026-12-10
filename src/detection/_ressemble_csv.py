import csv


def _ressemble_csv(texte):
    """Au moins deux lignes avec le même nombre de séparateurs (virgule, point-virgule, tabulation ou barre)."""
    lignes = [l for l in texte.splitlines()[:20] if l.strip()]
    if len(lignes) < 2:
        return False
    try:
        sep = csv.Sniffer().sniff("\n".join(lignes), delimiters=",;\t|").delimiter
    except csv.Error:
        return False
    if sep == "|" and lignes[0].lstrip().startswith("|"):  # tableau Markdown
        return False
    entieres = lignes if len(lignes) < 20 else lignes[:-1]  # la dernière ligne d'un échantillon peut être coupée
    comptes = {l.count(sep) for l in entieres}
    return len(comptes) == 1 and comptes.pop() >= 1
