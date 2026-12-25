import os
import shutil


def _relier(source, destination):
    """Le même fichier sous un second nom : instantané, sans place en plus ; recopié si le disque ne sait pas faire."""
    try:
        os.link(source, destination)
    except OSError:
        shutil.copyfile(source, destination)
