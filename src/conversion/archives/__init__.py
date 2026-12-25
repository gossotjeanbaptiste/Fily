"""Conversions d'archives : ZIP, 7Z, TAR et TAR.GZ vers ZIP ou TAR.GZ. Le contenu passe d'une archive à l'autre sans être
extrait sur le disque, sauf celui d'un 7Z. Écarté : tar.exe de Windows, qui plante sur un nom avec un accent."""

PROTEGEE = "Cette archive est protégée par un mot de passe : Fily ne peut pas l'ouvrir."

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par archives.nom
from ._nom_sur import _nom_sur  # noqa: E402,F401
from ._lire_zip import _lire_zip  # noqa: E402,F401
from ._lire_tar import _lire_tar  # noqa: E402,F401
from ._lire_7z import _lire_7z  # noqa: E402,F401
from ._ecrire_zip import _ecrire_zip  # noqa: E402,F401
from ._ecrire_tgz import _ecrire_tgz  # noqa: E402,F401
from .convertir_archive import convertir_archive  # noqa: E402,F401
