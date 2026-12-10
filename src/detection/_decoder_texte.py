def _decoder_texte(debut, tronque):
    """Le début du fichier en texte, ou None s'il contient des octets de fichier binaire."""
    if debut[:2] in (b"\xff\xfe", b"\xfe\xff"):  # UTF-16 (« Unicode » de Notepad, export texte d'Excel)
        debut = debut[:len(debut) // 2 * 2]
        return debut.decode("utf-16", errors="replace")
    if b"\x00" in debut:
        return None
    try:
        texte = debut.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        if tronque and e.start >= len(debut) - 4:  # échantillon coupé au milieu d'un caractère accentué
            texte = debut[:e.start].decode("utf-8-sig")
        else:
            texte = debut.decode("cp1252", errors="replace")
    controles = sum(1 for c in texte if ord(c) < 32 and c not in "\t\r\n\f")
    return texte if controles <= len(texte) // 100 else None
