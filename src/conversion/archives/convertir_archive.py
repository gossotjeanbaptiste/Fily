import logging
import lzma
import tarfile
import zipfile
import zlib

import conversion
import formats
from conversion import archives


class _Suivi:
    """Fichier ouvert qui appelle progression à chaque lecture : la croix arrête même au milieu d'un gros fichier."""
    def __init__(self, f, progression):
        self.f, self.progression = f, progression

    def read(self, n=-1):
        self.progression(None)
        return self.f.read(n)


def convertir_archive(source, sortie, cible, progression=lambda fraction: None):
    """Range le contenu de l'archive source dans une archive ZIP ou TAR.GZ (tgz) : noms, dossiers et dates sont gardés."""
    import py7zr
    lire = {"zip": archives._lire_zip, "7z": archives._lire_7z}.get(formats.extension(source.name), archives._lire_tar)

    def entrees():
        for nom, date, taille, f in lire(source, sortie.parent):
            progression(None)
            if nom := archives._nom_sur(nom):   # vide : la racine « ./ » d'un TAR
                yield nom, date, taille, f and _Suivi(f, progression)
    try:
        {"zip": archives._ecrire_zip, "tgz": archives._ecrire_tgz}[cible](entrees(), sortie)
    except py7zr.exceptions.PasswordRequired as e:   # 7Z dont même la liste des fichiers est chiffrée
        raise conversion.ErreurConversion(archives.PROTEGEE) from e
    except (zipfile.BadZipFile, tarfile.TarError, py7zr.exceptions.ArchiveError, zlib.error, lzma.LZMAError, EOFError, NotImplementedError) as e:
        logging.getLogger("fily").warning("archive : %r", e)
        raise conversion.ErreurConversion("Cette archive est abîmée, ou compressée d'une façon que Fily ne connaît pas.") from e
