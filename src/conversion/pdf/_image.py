from conversion import pdf


def _image(doc, rang, echelle=None, cote=None):
    """La page de ce rang en image, à cette échelle, ou à celle qui donne ce plus grand côté en pixels."""
    with pdf.VERROU:
        page = doc[rang]
        return page.render(scale=echelle or cote / max(page.get_size())).to_pil()
