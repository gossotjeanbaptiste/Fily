from conversion import pdf


def _fermer(doc):
    with pdf.VERROU:
        doc.close()
