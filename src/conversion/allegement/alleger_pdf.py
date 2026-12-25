import conversion
from conversion import allegement, images
from conversion import pdf as pdfs


def alleger_pdf(source, dossier, progression, poids, acceptes=None, cote=None, reduire=True):
    """(fichier, bilan) : les images du PDF sont recompressées juste assez ; il reste un PDF, au texte intact."""
    from pypdf import PdfReader
    vue = lambda d: pdfs._image(d, 0, min(2, 1600 / max(d.get_page_size(0))))   # noqa: E731
    doc = pdfs._ouvrir(source)   # erreur claire s'il est protégé ou endommagé
    try:
        avant, pages = vue(doc), len(doc)
    finally:
        pdfs._fermer(doc)
    bilan = allegement._bilan("pdf", "pdf", apercu=True, images=0)
    if source.stat().st_size <= poids:
        images._poser_apercus(dossier, avant, avant)
        return source, bilan
    try:
        with PdfReader(str(source)) as lu:
            protege, formulaire = lu.is_encrypted, None if lu.is_encrypted else lu.trailer["/Root"].get("/AcroForm")
            signe = formulaire is not None and int(formulaire.get_object().get("/SigFlags", 0)) & 1
        if protege or signe:
            raise conversion.ErreurConversion("Ce PDF est signé : l'alléger annulerait sa signature." if signe else "Ce PDF est protégé : Fily ne peut pas le réécrire.")
        trouve = allegement._premier_niveau(lambda c, q: allegement._pdf_allege(source, c, q, progression), poids, reduire, progression)
    except (conversion.ErreurConversion, MemoryError):
        raise
    except Exception as e:   # pypdf lève de tout sur un PDF bancal que pdfium, plus souple, sait montrer
        raise conversion.ErreurConversion("Ce PDF est abîmé : il se lit, mais Fily ne peut pas le réécrire.") from e
    if not trouve:
        raise allegement._impossible(poids, "le PDF", "Ce qui pèse n'est pas une image, ou est une image que Fily ne touche pas (couleurs d'imprimerie, scan en noir et blanc). Augmentez le poids maximum." if reduire
                                     else "Autorisez la réduction des dimensions des images.")
    sortie = dossier / f"{source.stem}-allege.pdf"
    sortie.write_bytes(trouve[0])
    doc = pdfs._ouvrir(sortie)
    try:
        if len(doc) != pages:
            raise conversion.ErreurConversion("Ce PDF est abîmé : il se lit, mais Fily ne peut pas le réécrire.")
        images._poser_apercus(dossier, avant, vue(doc))
    finally:
        pdfs._fermer(doc)
    bilan.update(images=trouve[1], intacte=False)
    return sortie, bilan
