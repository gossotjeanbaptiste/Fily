# identifiant d'un flux vidéo dans un fichier ASF (BC19EFC0-5B4D-11CF-A8FD-00805F5C442B, octets dans l'ordre du fichier)
VIDEO = bytes.fromhex("C0EF19BC4D5BCF11A8FD00805F5C442B")


def _asf(debut, fin):
    """Conteneur Windows Media (ASF) : WMV s'il contient un flux vidéo, sinon WMA."""
    return "wmv" if VIDEO in debut else "wma"
