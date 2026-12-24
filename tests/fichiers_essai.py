"""Fichiers d'essai écrits à la main, sans réseau : PSD, DNG, en-têtes TIFF de photos RAW, classeur ODS."""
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


def dng(largeur=32, hauteur=32, date=None):
    """Petit DNG brut (mosaïque de Bayer RGGB, 16 bits) que LibRaw sait développer."""
    pixels = b"".join(struct.pack("<H", (20000 if (x + y) % 2 else 40000)) for y in range(hauteur) for x in range(largeur))
    balises = {254: (4, [0]), 256: (4, [largeur]), 257: (4, [hauteur]), 258: (3, [16]), 259: (3, [1]), 262: (3, [32803]),
               271: (2, b"Fily"), 272: (2, b"Essai"), 273: (4, "DONNEES"), 277: (3, [1]), 278: (4, [hauteur]),
               279: (4, [len(pixels)]), 284: (3, [1]), 33421: (3, [2, 2]), 33422: (1, [0, 1, 1, 2]),
               50706: (1, [1, 4, 0, 0]), 50708: (2, b"Fily Essai"), 50717: (4, [65535]),
               50721: (10, [1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1]), 50778: (3, [21])}
    if date:
        balises[306] = (2, date)
    return tiff(dict(sorted(balises.items())), pixels)


def psd(image):
    """PSD RVB 8 bits sans calques, non compressé (Pillow lit son image aplatie)."""
    l, h = image.size
    plans = b"".join(image.convert("RGB").getchannel(c).tobytes() for c in "RGB")
    return (b"8BPS" + struct.pack(">H6xHIIHH", 1, 3, h, l, 8, 3) + struct.pack(">III", 0, 0, 0)
            + struct.pack(">H", 0) + plans)


def ods(rangees):
    """Classeur OpenDocument minimal : mimetype non compressé en tête (comme LibreOffice), content.xml, et leur liste."""
    import io
    import zipfile
    from xml.sax.saxutils import escape
    cellule = lambda v: (f'<table:table-cell office:value-type="float" office:value="{v}"/>' if isinstance(v, (int, float))
                         else f'<table:table-cell office:value-type="string"><text:p>{escape(v)}</text:p></table:table-cell>')
    lignes = "".join(f"<table:table-row>{''.join(cellule(v) for v in r)}"
                     '<table:table-cell table:number-columns-repeated="16380"/></table:table-row>' for r in rangees)
    contenu = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content '
               'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:spreadsheet>'
               f'<table:table table:name="Feuille1">{lignes}<table:table-row table:number-rows-repeated="1048000">'
               '<table:table-cell table:number-columns-repeated="16384"/></table:table-row></table:table>'
               '</office:spreadsheet></office:body></office:document-content>')
    brut = io.BytesIO()
    with zipfile.ZipFile(brut, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.oasis.opendocument.spreadsheet")
        z.writestr("content.xml", contenu, zipfile.ZIP_DEFLATED)
        z.writestr("META-INF/manifest.xml", '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                   '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
                   '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>')
    return brut.getvalue()


def ole(flux, classe=b""):
    """Fichier OLE (format des .msg et .xls) : flux {"chemin/nom": octets}, un niveau de dossier au plus ;
    classe : identifiant du programme (Word, Excel), rangé dans la racine.
    Chaque flux est allongé de zéros jusqu'à 4096 octets, pour rester hors du « mini-flux » (plus simple à écrire)."""
    import struct
    FIN, LIBRE, FAT = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD
    secteurs, fat, entrees = [], [], []

    def chaine(octets):
        debut = len(secteurs)
        for i in range(0, len(octets), 512):
            secteurs.append(octets[i:i + 512].ljust(512, b"\x00"))
            fat.append(len(secteurs) if i + 512 < len(octets) else FIN)
        return debut

    def entree(nom, genre, debut=FIN, taille=0):
        entrees.append(dict(nom=nom, genre=genre, debut=debut, taille=taille, droite=LIBRE, enfant=LIBRE))
        return len(entrees) - 1

    racine = entree("Root Entry", 5)
    dossiers = {}
    for chemin, octets in flux.items():
        *dossier, nom = chemin.split("/")
        octets = octets.ljust(4096, b"\x00")
        n = entree(nom, 2, chaine(octets), len(octets))
        parent = racine
        if dossier:
            if dossier[0] not in dossiers:
                dossiers[dossier[0]] = entree(dossier[0], 1)
                _ajouter(entrees, racine, dossiers[dossier[0]])
            parent = dossiers[dossier[0]]
        _ajouter(entrees, parent, n)
    repertoire = b""
    for e in entrees:
        nom = e["nom"].encode("utf-16-le") + b"\x00\x00"
        repertoire += (nom.ljust(64, b"\x00") + struct.pack("<HBBIII", len(nom), e["genre"], 1, LIBRE, e["droite"], e["enfant"])
                       + (classe if e is entrees[racine] else b"").ljust(36, b"\x00") + struct.pack("<III", e["debut"], e["taille"], 0))
    premier_rep = chaine(repertoire.ljust(-(-len(repertoire) // 512) * 512, b"\x00"))
    secteur_fat = len(secteurs)
    fat.append(FAT)
    secteurs.append(b"".join(struct.pack("<I", v) for v in fat).ljust(512, b"\xff"))
    entete = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 16 + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + b"\x00" * 6
              + struct.pack("<IIIIIIIII", 0, 1, premier_rep, 0, 4096, FIN, 0, FIN, 0)
              + struct.pack("<I", secteur_fat) + b"\xff" * 4 * 108)
    return entete + b"".join(secteurs)


def _ajouter(entrees, parent, n):
    """Range n parmi les enfants de parent : une simple chaîne de frères à droite (arbre dégénéré, mais valide)."""
    if entrees[parent]["enfant"] == 0xFFFFFFFF:
        entrees[parent]["enfant"] = n
        return
    i = entrees[parent]["enfant"]
    while entrees[i]["droite"] != 0xFFFFFFFF:
        i = entrees[i]["droite"]
    entrees[i]["droite"] = n


def bgcode(compression=1, apercus=True):
    """Petit BGCODE : informations, deux aperçus, réglages, puis un bloc de G-code sans MeatPack, compressé au choix."""
    import io
    import zlib
    from PIL import Image

    def bloc(genre, parametres, donnees, compression=0):
        reduit = zlib.compress(donnees) if compression == 1 else _heatshrink(donnees, 9 + compression) if compression else donnees
        tete = struct.pack("<HHI", genre, compression, len(donnees)) + (struct.pack("<I", len(reduit)) if compression else b"")
        tete += struct.pack(f"<{len(parametres)}H", *parametres) + reduit
        return tete + struct.pack("<I", zlib.crc32(tete))

    def png(taille):
        f = io.BytesIO()
        Image.new("RGB", taille, "red").save(f, "PNG")
        return f.getvalue()
    vignettes = b"".join(bloc(5, (0, *t), png(t)) for t in ((8, 4), (2, 2))) if apercus else b""
    return (struct.pack("<4sIH", b"GCDE", 1, 1) + bloc(0, (0,), b"Producer=Essai\n") + bloc(3, (0,), b"printer_model=MK4\n") + vignettes
            + bloc(4, (0,), b"temps=1m\n") + bloc(2, (0,), b"couche=0.2\n", 1) + bloc(1, (0,), b"G28\n" + b"G1 X1\n" * 3, compression))


def _heatshrink(donnees, fenetre):
    """Tel quel, sauf les 12 derniers octets : recopie de ce qui précède de 6 octets (elle se chevauche)."""
    bits = "".join(f"1{o:08b}" for o in donnees[:-12]) + f"0{6 - 1:0{fenetre}b}{12 - 1:04b}"
    bits += "0" * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")
