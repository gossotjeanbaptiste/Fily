"""Filigrane : un texte ou un logo posé sur des copies d'images et de PDF (page Filigrane). L'aperçu et la copie passent par
la même fonction (_poser) : ils se ressemblent toujours."""

POSITIONS = ("partout", "centre", "coin")
PENTE = 25          # degrés : un texte penché gêne moins la lecture et se recadre mal
COTE_CALQUE = 1600   # plus petit côté du calque posé sur une page de PDF, en pixels (190 points par pouce sur un A4)
SORTIES = {"jpg": 92, "png": None, "webp": 90, "avif": 80, "tiff": None, "bmp": None}   # formats gardés, avec leur qualité ; les autres : JPG ou PNG
# polices de Windows, essayées dans l'ordre jusqu'à celle qui connaît toutes les lettres du texte
POLICES = ("segoeuib.ttf", "arialbd.ttf", "YuGothB.ttc", "msyhbd.ttc", "malgunbd.ttf", "seguisym.ttf", "seguiemj.ttf")

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par filigrane.nom
from ._police import _police  # noqa: E402,F401
from ._motif import _motif  # noqa: E402,F401
from ._poser import _poser  # noqa: E402,F401
from ._sur_image import _sur_image  # noqa: E402,F401
from ._sur_pdf import _sur_pdf  # noqa: E402,F401
from .creer_filigranes import creer_filigranes  # noqa: E402,F401
