"""Conversions d'un PDF (pypdfium2, le moteur PDF de Chrome) : chaque page en image, son texte, ou un Word qui garde
le texte et les paragraphes mais pas la mise en page. Page PDF : préparer les fichiers déposés, puis assembler leurs
pages dans un nouveau PDF (pypdf), avec l'image d'une signature au besoin."""
import threading

DPI = 150   # définition des pages rendues en image
A4 = 842    # plus grand côté d'une page A4, en points
VERROU = threading.RLock()   # pdfium ne supporte pas deux appels à la fois (vignettes, conversions en parallèle)

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par pdf.nom
from ._Protege import _Protege  # noqa: E402,F401
from ._ouvrir import _ouvrir  # noqa: E402,F401
from ._fermer import _fermer  # noqa: E402,F401
from ._signe import _signe  # noqa: E402,F401
from ._image import _image  # noqa: E402,F401
from ._pages_en_images import _pages_en_images  # noqa: E402,F401
from ._texte_des_pages import _texte_des_pages  # noqa: E402,F401
from ._en_html import _en_html  # noqa: E402,F401
from .convertir_pdf import convertir_pdf  # noqa: E402,F401
from .lire_signature import lire_signature  # noqa: E402,F401
from .signature_depuis_photo import signature_depuis_photo  # noqa: E402,F401
from ._poser_signature import _poser_signature  # noqa: E402,F401
from .preparer_pdf import preparer_pdf  # noqa: E402,F401
from .assembler_pdf import assembler_pdf  # noqa: E402,F401
