import csv
import io

import conversion
from conversion import donnees

csv.field_size_limit(2 ** 31 - 1)   # le module refuse sinon un champ de plus de 131 072 caractères


def lire_csv(source):
    """Lignes d'un CSV (séparateur deviné : virgule, point-virgule, tabulation ou barre ; UTF-16, UTF-8 ou Windows-1252).
    Une ligne plus longue que l'en-tête garde ses valeurs (colonne_N), une plus courte est complétée par des vides."""
    texte = conversion._decoder(source.read_bytes())
    try:
        # doublequote : le module y renonce s'il ne voit aucun "" au début, et couperait mal une cellule plus loin
        options = {"dialect": csv.Sniffer().sniff(texte[:8192], delimiters=",;\t|"), "doublequote": True}
    except csv.Error:   # trop peu de lignes, ou lignes inégales : le séparateur le plus fréquent de l'en-tête
        options = {"delimiter": max(",;\t|", key=texte.split("\n", 1)[0].count)}
    f = io.StringIO(texte, newline="")   # newline="" : un retour à la ligne dans une cellule entre guillemets est gardé
    return donnees._en_lignes(r for r in csv.reader(f, **options) if r)
