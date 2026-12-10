import csv

from conversion import donnees


def ecrire_csv(lignes, sortie):
    with open(sortie, "w", newline="", encoding="utf-8-sig") as f:  # BOM : Excel lit les accents
        w = csv.DictWriter(f, fieldnames=donnees._colonnes(lignes))
        w.writeheader()
        w.writerows({k: donnees._cellule(v) for k, v in ligne.items()} for ligne in lignes)
