import tempfile
from pathlib import Path

from conversion import lecture


def langues():
    """Langues que Windows sait lire sur ce PC : [{code, nom}]. Vide si aucune n'est installée."""
    with tempfile.TemporaryDirectory(prefix="fily-langues-") as dossier:
        sortie = Path(dossier) / "langues.txt"
        lecture._powershell("-Sortie", str(sortie))
        lignes = [ligne.split("\t") for ligne in sortie.read_text(encoding="utf-8").splitlines() if "\t" in ligne]
    return [{"code": code, "nom": nom[:1].upper() + nom[1:]} for code, nom in lignes]
