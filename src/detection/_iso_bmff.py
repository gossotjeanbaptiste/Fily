def _iso_bmff(debut, fin):
    """Conteneur ISO (« ftyp » à l'octet 4) : la marque dit si c'est une photo HEIC/AVIF, un RAW CR3 de Canon, un M4A, un MOV ou un MP4."""
    taille = int.from_bytes(debut[:4], "big")
    marques = {debut[8:12]} | {debut[i:i + 4] for i in range(16, min(taille, 64), 4)}
    principale = debut[8:12]
    if marques & {b"avif", b"avis"}:
        return "avif"
    if principale == b"crx ":   # photo RAW de Canon
        return "cr3"
    if principale in (b"heic", b"heix", b"heim", b"heis", b"hevc", b"mif1", b"msf1"):
        return "heic"
    return {b"M4A ": "m4a", b"M4B ": "m4a", b"qt  ": "mov", b"M4V ": "m4v", b"M4VH": "m4v"}.get(principale, "mp4")
