from conversion import bureautique, pdf


def convertir_bureautique(source, sortie, cible, progression):
    """DOC, ODT, RTF, PPTX ou ODP -> PDF (par LibreOffice), ou ses pages en PNG, JPG, WEBP (comme un PDF).
    Renvoie le chemin produit."""
    fichier_pdf = bureautique.lancer_libreoffice(source, sortie.parent, progression)
    if cible == "pdf":
        return fichier_pdf.replace(sortie)
    try:
        return pdf.convertir_pdf(fichier_pdf, sortie, cible, progression)
    finally:
        fichier_pdf.unlink(missing_ok=True)
