import html

import langue
from conversion import documents


# contenu venu d'ailleurs (un e-mail) : la page n'exécute rien et ne charge rien d'Internet (pixels espions compris)
PROTECTION = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; '
              'img-src data:">\n')


def ecrire_html(fragment, titre, sortie, protege=False):
    page = (f'<!DOCTYPE html>\n<html lang="{langue.courante()}">\n<head>\n<meta charset="utf-8">\n{PROTECTION if protege else ""}<title>{html.escape(titre)}</title>\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<style>{documents.STYLE_HTML}</style>\n'
            f"</head>\n<body>\n{fragment}\n</body>\n</html>\n")
    sortie.write_text(page, encoding="utf-8")
