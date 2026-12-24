def _heatshrink(donnees, fenetre, taille):
    """Décompresse du heatshrink (LZSS, bits de poids fort d'abord, recopies de 16 octets au plus) jusqu'à taille.
    Bit 1 : un octet tel quel. Bit 0 : recul sur « fenetre » bits, puis longueur sur 4 bits."""
    d, sortie, p, fin = donnees + b"\0\0\0", bytearray(), 0, len(donnees) * 8
    recopie, masque = 1 + fenetre + 4, (1 << fenetre) - 1
    while len(sortie) < taille:
        i = p >> 3
        bits = (d[i] << 16 | d[i + 1] << 8 | d[i + 2]) << (p & 7) & 0xFFFFFF if p < fin else 0
        p += 9 if bits & 0x800000 else recopie
        if p > fin:
            raise ValueError("données coupées")
        if bits & 0x800000:
            sortie.append(bits >> 15 & 0xFF)
            continue
        recul, longueur = (bits >> (23 - fenetre) & masque) + 1, (bits >> (19 - fenetre) & 15) + 1
        debut = len(sortie) - recul
        if debut < 0:
            raise ValueError("recul avant le début")
        morceau = sortie[debut:debut + longueur]
        sortie += morceau if recul >= longueur else (morceau * longueur)[:longueur]
    return bytes(sortie[:taille])
