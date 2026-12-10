from pathlib import Path


def extension(nom):
    """Extension en minuscules, sans le point (« Photo.JPG » -> « jpg », « LISEZMOI » -> « »)."""
    return Path(nom).suffix.lower().lstrip(".")
