def _decoder(brut):
    """Texte d'un fichier : UTF-16 (fichiers « Unicode » de Notepad ou d'Excel, repérés à leur BOM), UTF-8, sinon
    Windows-1252."""
    if brut[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return brut.decode("utf-16", errors="replace")
    try:
        return brut.decode("utf-8-sig")
    except UnicodeDecodeError:
        return brut.decode("cp1252", errors="replace")
