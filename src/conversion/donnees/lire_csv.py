import csv


def lire_csv(source):
    """Lignes d'un CSV (séparateur deviné : virgule, point-virgule, tabulation ou barre ; UTF-8 ou Windows-1252)."""
    brut = source.read_bytes()
    for codage in ("utf-8-sig", "cp1252"):
        try:
            texte = brut.decode(codage)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialecte = csv.Sniffer().sniff(texte[:8192], delimiters=",;\t|")
    except csv.Error:
        dialecte = csv.excel
    return [dict(r) for r in csv.DictReader(texte.splitlines(), dialect=dialecte)]
