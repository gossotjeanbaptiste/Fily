import conversion
from conversion import images, pdf


def preparer_pdf(source, famille, mot_de_passe=None):
    """Un fichier déposé sur la page PDF, prêt à être assemblé : (chemin d'un PDF sans mot de passe, tailles de ses pages
    en points, est-il signé). Une image devient un PDF, réduite au format A4 si elle le dépasse."""
    from pypdf import PdfReader, PdfWriter
    pret = source.with_name("pages.pdf")
    if famille == "image":
        images.convertir_image(source, pret, "pdf")
        source.unlink()
        source = pret
    doc = pdf._ouvrir(source, mot_de_passe)   # erreur claire s'il est protégé ou endommagé
    try:
        with pdf.VERROU:
            tailles = [doc.get_page_size(i) for i in range(len(doc))]
    finally:
        pdf._fermer(doc)
    if not tailles:
        raise conversion.ErreurConversion("Ce PDF n'a aucune page.")
    try:
        with PdfReader(str(source), password=mot_de_passe or None) as lu:
            formulaire = lu.trailer["/Root"].get("/AcroForm")
            signe = formulaire is not None and bool(int(formulaire.get_object().get("/SigFlags", 0)) & 1)
            echelles = [min(1, pdf.A4 / max(t)) if famille == "image" else 1 for t in tailles]
            if lu.is_encrypted or min(echelles) < 1:
                ecrit = PdfWriter(clone_from=lu)
                for page, echelle in zip(ecrit.pages, echelles):
                    if echelle < 1:   # un point par pixel : une photo ferait plus d'un mètre de côté à côté d'un A4
                        page.scale_by(echelle)
                neuf = source.with_name("neuf.pdf")
                ecrit.write(str(neuf))
                source.unlink() if source == pret else None
                source, tailles = neuf, [(l * e, h * e) for (l, h), e in zip(tailles, echelles)]
            elif len(lu.pages) != len(tailles):
                raise ValueError("pages perdues")
    except MemoryError:
        raise
    except Exception as e:   # pypdf lève de tout sur un PDF bancal que pdfium, plus souple, sait montrer
        raise conversion.ErreurConversion("Ce PDF est abîmé : il se lit, mais Fily ne peut pas le réécrire.") from e
    return source, tailles, signe
