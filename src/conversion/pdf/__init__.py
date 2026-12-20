"""Conversions d'un PDF (pypdfium2, le moteur PDF de Chrome) : chaque page en image, son texte, ou un Word qui garde
le texte et les paragraphes mais pas la mise en page."""
DPI = 150   # définition des pages rendues en image

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par pdf.nom
from ._ouvrir import _ouvrir  # noqa: E402,F401
from ._pages_en_images import _pages_en_images  # noqa: E402,F401
from ._texte_des_pages import _texte_des_pages  # noqa: E402,F401
from ._en_html import _en_html  # noqa: E402,F401
from .convertir_pdf import convertir_pdf  # noqa: E402,F401
