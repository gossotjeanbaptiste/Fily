import csv
import io

import conversion
from conversion import donnees


def lire_csv(source):
    """Lignes d'un CSV (séparateur deviné : virgule, point-virgule, tabulation ou barre ; UTF-16, UTF-8 ou Windows-1252)."""
    texte = conversion._decoder(source.read_bytes())
    try:
        dialecte = csv.Sniffer().sniff(texte[:8192], delimiters=",;\t|")
    except csv.Error:
        dialecte = csv.excel
    f = io.StringIO(texte, newline="")   # newline="" : un retour à la ligne dans une cellule entre guillemets est gardé
    entete = donnees._noms_uniques(next(csv.reader(f, dialecte), []))
    return [dict(r) for r in csv.DictReader(f, fieldnames=entete, dialect=dialecte)]
