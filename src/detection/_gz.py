import zlib


def _gz(debut, fin):
    """GZip : « tgz » s'il contient une archive TAR (« ustar » à l'octet 257), sinon « gzip » (un seul fichier compressé)."""
    try:
        contenu = zlib.decompressobj(31).decompress(debut, 512)   # 31 : avec l'en-tête GZip
    except zlib.error:
        return "gzip"
    return "tgz" if contenu[257:262] == b"ustar" else "gzip"
