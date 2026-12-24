import struct
import zlib

import conversion
from conversion import impression


def _blocs(f):
    """Blocs d'un BGCODE ouvert : (type, paramètres, contenu décompressé). Chaque somme de contrôle est vérifiée : un
    G-code abîmé ne doit pas arriver sur une imprimante."""
    def lire(n):
        octets = f.read(n)
        if len(octets) != n:
            raise conversion.ErreurConversion(impression.ENDOMMAGE)
        return octets
    magie, version, controle = struct.unpack("<4sIH", lire(10))
    if magie != b"GCDE" or controle > 1:
        raise conversion.ErreurConversion(impression.ENDOMMAGE)
    if version != 1:
        raise conversion.ErreurConversion("Version de BGCODE inconnue de Fily.")
    while debut := f.read(1):
        entete = debut + lire(7)
        genre, compression, taille = struct.unpack("<HHI", entete)
        compresse = taille
        if compression:
            entete += lire(4)
            compresse = struct.unpack("<I", entete[8:])[0]
        if compression > 3 or max(taille, compresse) > impression.BLOC_MAX:
            raise conversion.ErreurConversion(impression.ENDOMMAGE)
        parametres, donnees = lire(6 if genre == impression.APERCU else 2), lire(compresse)
        if controle and zlib.crc32(entete + parametres + donnees) != struct.unpack("<I", lire(4))[0]:
            raise conversion.ErreurConversion(impression.ENDOMMAGE)
        try:
            if compression == 1:
                donnees = zlib.decompressobj().decompress(donnees, taille) if taille else b""
            elif compression:
                donnees = impression._heatshrink(donnees, 9 + compression, taille)   # fenêtre de 11 ou 12 bits
        except (ValueError, zlib.error) as e:
            raise conversion.ErreurConversion(impression.ENDOMMAGE) from e
        if len(donnees) != taille:
            raise conversion.ErreurConversion(impression.ENDOMMAGE)
        yield genre, struct.unpack(f"<{len(parametres) // 2}H", parametres), donnees
