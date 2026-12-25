import functools
import os
from pathlib import Path

# police du PDF remplacée : (nom, fichiers de Windows : normal, gras, italique, gras italique)
POLICES = {"helvetica": ("FilyTexte", ("arial", "arialbd", "ariali", "arialbi")),
           "courier": ("FilyCode", ("consola", "consolab", "consolai", "consolaz"))}


@functools.lru_cache(maxsize=1)
def _polices_pdf():
    """Écrit les PDF avec Arial et Consolas, installées avec Windows : Helvetica et Courier, les polices de base du PDF,
    ne connaissent que l'Europe de l'Ouest et mettent un carré à la place des autres lettres (polonais, russe, grec…).
    Une police absente : celle de base reste."""
    from reportlab.lib.fonts import addMapping
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFError, TTFont
    from xhtml2pdf.default import DEFAULT_FONT
    # shortcut: ni japonais, ni chinois, ni emojis dans ces deux polices ; en choisir une par alphabet si ça manque
    dossier = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "Fonts"
    for base, (nom, fichiers) in POLICES.items():
        try:
            for i, fichier in enumerate(fichiers):
                pdfmetrics.registerFont(TTFont(f"{nom}{i}", str(dossier / f"{fichier}.ttf")))
        except (OSError, TTFError):
            continue
        for i in range(4):
            addMapping(nom, i & 1, i >> 1, f"{nom}{i}")
        DEFAULT_FONT[base] = nom
