def _zip(debut, fin):
    """Archive ZIP (« PK ») : EPUB, XLSX (XLSM s'il a des macros), DOCX, PPTX et OpenDocument (ODS, ODP, ODT) sont des ZIP reconnaissables aux fichiers qu'ils
    contiennent, listés au début (en-têtes locaux) et à la fin (répertoire central)."""
    contenu = debut + fin
    for repere, ext in ((b"mimetypeapplication/epub+zip", "epub"), (b"3D/3dmodel.model", "3mf"), (b"xl/vbaProject.bin", "xlsm"), (b"xl/workbook.xml", "xlsx"), (b"word/document.xml", "docx"), (b"ppt/presentation.xml", "pptx"),
                        (b"opendocument.spreadsheet", "ods"), (b"opendocument.presentation", "odp"),
                        (b"application/vnd.oasis.opendocument", "odt"), (b"META-INF/MANIFEST.MF", "jar")):
        if repere in contenu:
            return ext
    return "zip"
