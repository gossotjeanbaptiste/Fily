from conversion import bureautique, pdf


def convertir_bureautique(source, sortie, cible, progression):
    """Document ou classeur -> PDF ou DOCX (par LibreOffice), ou ses pages en PNG, JPG, WEBP (comme un PDF).
    Renvoie le chemin produit."""
    if cible in ("pdf", "docx"):
        return bureautique.lancer_libreoffice(source, sortie.parent, progression, cible).replace(sortie)
    fichier_pdf = bureautique.lancer_libreoffice(source, sortie.parent, progression)
    try:
        return pdf.convertir_pdf(fichier_pdf, sortie, cible, progression)
    finally:
        fichier_pdf.unlink(missing_ok=True)
