import zipfile
from pathlib import Path

import conversion
from conversion import filigrane


def creer_filigranes(dossier, progression, fichiers, **reglages):
    """Une copie avec filigrane de chaque fichier : [(chemin, nom d'origine)]. Renvoie la copie, ou un .zip dès la deuxième."""
    copies, pris = [], set()
    for i, (source, nom) in enumerate(fichiers):
        def avancer(part, fait=i):
            progression((fait + part) / len(fichiers))
        avancer(0)
        sortie = dossier / f"copie{i}"
        copie = filigrane._sur_pdf(source, sortie, avancer, **reglages) if source.suffix == ".pdf" else filigrane._sur_image(source, sortie, **reglages)
        copies.append((copie, conversion._nom_libre(f"{Path(nom).stem}-filigrane{copie.suffix}", pris)))
    if len(copies) == 1:
        return copies[0][0]
    sortie = dossier / "resultat.zip"
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_STORED) as z:   # images et PDF : déjà compressés
        for copie, nom in copies:
            z.write(copie, nom)
            copie.unlink()
    return sortie
