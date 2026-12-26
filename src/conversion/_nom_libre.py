from pathlib import Path


def _nom_libre(nom, pris):
    """nom, ou « photo (2).png » s'il est déjà dans pris (Windows ignore les majuscules) ; il y est ajouté."""
    base, n = Path(nom), 1
    while nom.casefold() in pris:
        n += 1
        nom = f"{base.stem} ({n}){base.suffix}"
    pris.add(nom.casefold())
    return nom
