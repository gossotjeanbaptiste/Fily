import detection

# (signature au début du fichier, extension, ou « _fonction » du paquet qui affine)
SIGNATURES = [
    (b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpg"), (b"GIF87a", "gif"), (b"GIF89a", "gif"),
    (b"II*\x00", "_tiff"), (b"MM\x00*", "_tiff"), (b"8BPS\x00\x01", "psd"),
    (b"\xff\x0a", "jxl"), (b"\x00\x00\x00\x0cJXL \r\n\x87\n", "jxl"), (b"DDS ", "dds"), (b"\xc1\x83\x2a\x9e", "uasset"), (b"RIFF", "_riff"), (b"\x1aE\xdf\xa3", "_ebml"),
    (b"OggS", "_ogg"), (b"fLaC", "flac"), (b"ID3", "mp3"), (b"0&\xb2u\x8ef\xcf\x11", "_asf"), (b"FLV", "flv"),
    (b"%PDF", "pdf"), (b"glTF", "glb"), (b"GCDE", "bgcode"), (b"ply\n", "ply"), (b"ply\r\n", "ply"), (b"OFF\n", "off"), (b"OFF\r\n", "off"),
    (b"PK\x03\x04", "_zip"), (b"PK\x05\x06", "_zip"), (b"7z\xbc\xaf\x27\x1c", "7z"), (b"Rar!\x1a\x07", "rar"),
    (b"\x1f\x8b", "_gz"), (b"{\\rtf", "rtf"), (b"\xd0\xcf\x11\xe0", "_ole"), (b"MZ", "exe"),
]


def _binaire(debut, fin):
    """Extension d'un format binaire reconnu à sa signature, ou None (texte ou inconnu)."""
    for signature, resultat in SIGNATURES:
        if debut.startswith(signature):
            return getattr(detection, resultat)(debut, fin) if resultat.startswith("_") else resultat
    if debut[257:262] == b"ustar":
        return "tar"
    if debut[4:8] == b"ftyp":
        return detection._iso_bmff(debut, fin)
    if debut[:2] == b"BM" and debut[6:10] == b"\x00\x00\x00\x00" and len(debut) > 26:
        return "bmp"
    if debut[:4] == b"\x00\x00\x01\x00" and debut[4:6] != b"\x00\x00" and len(debut) > 22:
        return "ico"
    if debut[:2] in (b"\xff\xfe", b"\xfe\xff"):  # texte UTF-16 : son BOM ressemble à une synchro MP3
        return None
    return detection._mpeg(debut, fin)
