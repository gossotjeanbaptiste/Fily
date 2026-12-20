"""Fichiers d'essai écrits à la main, sans réseau : PSD, DNG et en-têtes TIFF de photos RAW."""
import struct

# types TIFF : 1 octet, 2 texte, 3 court, 4 long, 10 rationnel signé
_TAILLE = {1: 1, 2: 1, 3: 2, 4: 4, 10: 8}


def tiff(balises, donnees=b"", entete=b"II*\x00"):
    """TIFF petit-boutiste à une page : balises {numéro: (type, valeurs)}, données de l'image à la fin."""
    n = len(balises)
    debut_valeurs = 8 + 2 + 12 * n + 4
    entrees, valeurs = b"", b""
    balises = {num: (t, [0] if v == "DONNEES" else v, v == "DONNEES") for num, (t, v) in balises.items()}
    place_donnees = debut_valeurs + sum(len(_octets(t, v)) for t, v, _ in balises.values() if len(_octets(t, v)) > 4)
    for num in sorted(balises):
        t, v, ici = balises[num]
        if ici:
            v = [place_donnees]
        brut = _octets(t, v)
        compte = len(brut) if t == 2 else len(v) // 2 if t == 10 else len(v)
        if len(brut) <= 4:
            entrees += struct.pack("<HHI", num, t, compte) + brut.ljust(4, b"\x00")
        else:
            entrees += struct.pack("<HHII", num, t, compte, debut_valeurs + len(valeurs))
            valeurs += brut
    return entete[:4] + struct.pack("<I", 8) + struct.pack("<H", n) + entrees + b"\x00" * 4 + valeurs + donnees


def _octets(t, v):
    if t == 2:
        return v + b"\x00" if isinstance(v, bytes) else v
    return b"".join(struct.pack({1: "<B", 3: "<H", 4: "<I", 10: "<i"}[t], x) for x in v)


def dng(largeur=32, hauteur=32):
    """Petit DNG brut (mosaïque de Bayer RGGB, 16 bits) que LibRaw sait développer."""
    pixels = b"".join(struct.pack("<H", (20000 if (x + y) % 2 else 40000)) for y in range(hauteur) for x in range(largeur))
    balises = {254: (4, [0]), 256: (4, [largeur]), 257: (4, [hauteur]), 258: (3, [16]), 259: (3, [1]), 262: (3, [32803]),
               271: (2, b"Fily"), 272: (2, b"Essai"), 273: (4, "DONNEES"), 277: (3, [1]), 278: (4, [hauteur]),
               279: (4, [len(pixels)]), 284: (3, [1]), 33421: (3, [2, 2]), 33422: (1, [0, 1, 1, 2]),
               50706: (1, [1, 4, 0, 0]), 50708: (2, b"Fily Essai"), 50717: (4, [65535]),
               50721: (10, [1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1]), 50778: (3, [21])}
    return tiff(balises, pixels)


def psd(image):
    """PSD RVB 8 bits sans calques, non compressé (Pillow lit son image aplatie)."""
    l, h = image.size
    plans = b"".join(image.convert("RGB").getchannel(c).tobytes() for c in "RGB")
    return (b"8BPS" + struct.pack(">H6xHIIHH", 1, 3, h, l, 8, 3) + struct.pack(">III", 0, 0, 0)
            + struct.pack(">H", 0) + plans)
