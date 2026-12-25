"""Conversions de documents (Markdown, texte brut, page HTML, Word, livre EPUB) en page HTML avec son style, PDF, Word,
Markdown ou texte brut."""

# style de la page HTML produite (une seule page autonome, rien à télécharger)
STYLE_HTML = """
body { max-width: 760px; margin: 48px auto; padding: 0 24px; font: 16px/1.65 "Segoe UI", system-ui, sans-serif; color: #1d1f24; }
h1, h2, h3, h4 { line-height: 1.25; margin: 1.6em 0 .6em; } h1 { font-size: 2em; } h2 { font-size: 1.5em; border-bottom: 1px solid #e3e4e8; padding-bottom: .3em; }
a { color: #5b4fe0; } img { max-width: 100%; }
code { font-family: Consolas, "Cascadia Mono", monospace; font-size: .9em; background: #f2f2f5; padding: .15em .35em; border-radius: 4px; }
pre { background: #f2f2f5; padding: 14px 16px; border-radius: 8px; overflow-x: auto; } pre code { background: none; padding: 0; }
blockquote { margin: 1em 0; padding: .2em 1em; border-left: 4px solid #c9c4ff; color: #4a4d57; background: #f7f6ff; }
table { border-collapse: collapse; margin: 1em 0; } th, td { border: 1px solid #d8d9de; padding: 6px 12px; text-align: left; } th { background: #f2f2f5; }
hr { border: 0; border-top: 1px solid #e3e4e8; margin: 2em 0; }
"""

# style du PDF (xhtml2pdf ne comprend qu'une partie du CSS)
STYLE_PDF = """
@page { size: A4; margin: 2cm; }
body { font-family: Helvetica; font-size: 11pt; line-height: 1.5; color: #1d1f24; }
h1 { font-size: 22pt; } h2 { font-size: 16pt; } h3 { font-size: 13pt; }
code, pre { font-family: Courier; font-size: 9.5pt; background-color: #f2f2f5; }
pre { padding: 8pt; }
blockquote { color: #4a4d57; margin-left: 12pt; }
table { border: 1px solid #d8d9de; } th, td { border: 1px solid #d8d9de; padding: 4pt; } th { background-color: #f2f2f5; }
"""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par documents.nom
from ._lire_texte import _lire_texte  # noqa: E402,F401
from ._en_html import _en_html  # noqa: E402,F401
from ._titre import _titre  # noqa: E402,F401
from ._images_en_texte import _images_en_texte  # noqa: E402,F401
from ._lien_local_seulement import _lien_local_seulement  # noqa: E402,F401
from ._HtmlVersDocx import _HtmlVersDocx  # noqa: E402,F401
from ._HtmlVersMarkdown import _HtmlVersMarkdown  # noqa: E402,F401
from ._nettoyer_html import _nettoyer_html  # noqa: E402,F401
from ._lire_html import _lire_html  # noqa: E402,F401
from ._lire_epub import _lire_epub  # noqa: E402,F401
from ._genre_liste import _genre_liste  # noqa: E402,F401
from ._lire_docx import _lire_docx  # noqa: E402,F401
from .ecrire_markdown import ecrire_markdown  # noqa: E402,F401
from .ecrire_texte import ecrire_texte  # noqa: E402,F401
from .ecrire_html import ecrire_html  # noqa: E402,F401
from ._polices_pdf import _polices_pdf  # noqa: E402,F401
from .ecrire_pdf import ecrire_pdf  # noqa: E402,F401
from .ecrire_docx import ecrire_docx  # noqa: E402,F401
from .convertir_document import convertir_document  # noqa: E402,F401
