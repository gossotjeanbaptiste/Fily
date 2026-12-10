import html

from conversion import documents


def ecrire_html(fragment, titre, sortie):
    page = (f'<!DOCTYPE html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<title>{html.escape(titre)}</title>\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<style>{documents.STYLE_HTML}</style>\n'
            f"</head>\n<body>\n{fragment}\n</body>\n</html>\n")
    sortie.write_text(page, encoding="utf-8")
