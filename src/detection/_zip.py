def _zip(debut, fin):
    """Archive ZIP (« PK ») : XLSX, DOCX, PPTX et OpenDocument sont des ZIP reconnaissables aux fichiers qu'ils
    contiennent, listés au début (en-têtes locaux) et à la fin (répertoire central)."""
    contenu = debut + fin
    for repere, ext in ((b"xl/workbook.xml", "xlsx"), (b"word/document.xml", "docx"), (b"ppt/presentation.xml", "pptx"),
                        (b"application/vnd.oasis.opendocument", "odt"), (b"META-INF/MANIFEST.MF", "jar")):
        if repere in contenu:
            return ext
    return "zip"
