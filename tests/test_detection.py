"""Détection du vrai format par le contenu : chaque piège de signature, le texte, et un fichier sans extension."""
import io
import zipfile

import pytest
from PIL import Image

import detection


def _image(fmt, **opts):
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), "red").save(buf, fmt, **opts)
    return buf.getvalue()


def _zip(*noms):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in noms:
            z.writestr(n, "x" * 200)
    return buf.getvalue()


def _ftyp(marque, compatibles=b""):
    corps = marque + b"\x00\x00\x00\x00" + compatibles
    return (8 + len(corps)).to_bytes(4, "big") + b"ftyp" + corps + b"\x00" * 64


def _detecter(contenu, nom="sans_extension"):
    return detection.detecter(contenu[:detection.TAILLE], contenu[-detection.TAILLE:], nom)


@pytest.mark.parametrize("fmt,ext", [("PNG", "png"), ("JPEG", "jpg"), ("GIF", "gif"), ("BMP", "bmp"), ("TIFF", "tiff"),
                                     ("WEBP", "webp"), ("ICO", "ico"), ("DDS", "dds")])
def test_images_reelles(fmt, ext):
    assert _detecter(_image(fmt)) == ext


def test_on_ne_croit_pas_l_extension():
    assert _detecter(_image("JPEG"), "photo.png") == "jpg"
    assert _detecter(b"nom;prix\nCafe;3\nThe;2\n", "image.png") == "csv"


@pytest.mark.parametrize("marque,compatibles,ext", [
    (b"heic", b"mif1heic", "heic"), (b"mif1", b"mif1heic", "heic"), (b"avif", b"avifmif1", "avif"),
    (b"mif1", b"avifmif1", "avif"), (b"M4A ", b"M4A isom", "m4a"), (b"qt  ", b"qt  ", "mov"),
    (b"isom", b"isomavc1", "mp4"), (b"mp42", b"mp42isom", "mp4"),
])
def test_conteneurs_iso_ftyp(marque, compatibles, ext):
    assert _detecter(_ftyp(marque, compatibles)) == ext


@pytest.mark.parametrize("contenu,ext", [
    (b"RIFF\x00\x00\x00\x00WAVEfmt " + b"\x00" * 40, "wav"),
    (b"RIFF\x00\x00\x00\x00AVI LIST" + b"\x00" * 40, "avi"),
    (b"\x1aE\xdf\xa3\x9fB\x86\x81\x01B\x82\x84webm" + b"\x00" * 40, "webm"),
    (b"\x1aE\xdf\xa3\xa3B\x86\x81\x01B\x82\x88matroska" + b"\x00" * 40, "mkv"),
    (b"OggS\x00\x02" + b"\x00" * 22 + b"\x01vorbis" + b"\x00" * 30, "ogg"),
    (b"OggS\x00\x02" + b"\x00" * 22 + b"OpusHead" + b"\x00" * 30, "opus"),
    (b"OggS\x00\x02" + b"\x00" * 22 + b"\x80theora" + b"\x00" * 30, "ogv"),
    (b"fLaC\x00\x00\x00\x22" + b"\x00" * 40, "flac"),
    (b"ID3\x04\x00\x00" + b"\x00" * 40, "mp3"),
    (b"\xff\xfb\x90\x64" + b"\x00" * 40, "mp3"),
    (b"\xff\xf1\x50\x80" + b"\x00" * 40, "aac"),
    (bytes.fromhex("3026B2758E66CF11A6D900AA0062CE6C") + b"\x00" * 30 + bytes.fromhex("C0EF19BC4D5BCF11A8FD00805F5C442B"), "wmv"),
    (bytes.fromhex("3026B2758E66CF11A6D900AA0062CE6C") + b"\x00" * 60, "wma"),
    (b"%PDF-1.7\n" + b"\x00" * 40, "pdf"),
    (b"MZ\x90\x00" + b"\x00" * 60, "exe"),
])
def test_signatures(contenu, ext):
    assert _detecter(contenu) == ext


def test_zip_selon_son_contenu():
    assert _detecter(_zip("[Content_Types].xml", "xl/workbook.xml")) == "xlsx"
    assert _detecter(_zip("[Content_Types].xml", "word/document.xml")) == "docx"
    assert _detecter(_zip("photo.jpg", "notes.txt")) == "zip"
    # gros XLSX : la liste des fichiers n'est qu'à la fin (répertoire central)
    gros = _zip(*[f"xl/media/image{i}.bin" for i in range(3)])
    gros = gros.replace(b"xl/media", b"zz/media")  # rien de reconnaissable au début...
    gros += b"xl/workbook.xml"                    # ...seulement dans la fin lue
    assert detection.detecter(gros[:100], gros[-200:], "x") == "xlsx"


def test_texte():
    assert _detecter(b'[{"a": 1}, {"a": 2}]') == "json"
    assert _detecter("nom;montant\nCafé;3,50\nThé;2,80\n".encode("cp1252")) == "csv"
    assert _detecter(b"# Titre\n\nUn paragraphe avec **du gras**.\n\n- un\n- deux\n") == "md"
    assert _detecter("Bonjour,\n\nCeci est une lettre toute simple.\n".encode()) == "txt"
    assert _detecter(b"| a | b |\n|---|---|\n| 1 | 2 |\n", "tableau") == "md"   # tableau Markdown, pas un CSV
    assert _detecter(b"juste du texte", "notes.md") == "md"                       # l'extension départage le texte
    assert _detecter(b"\x00\x01\x02\x03binaire") is None


def test_fichier_sur_disque_sans_extension(tmp_path):
    f = tmp_path / "IMG_2041"
    f.write_bytes(_image("PNG"))
    assert detection.detecter_fichier(f, f.name) == "png"


def test_texte_utf16_et_csv_entre_guillemets():
    utf16 = b"\xff\xfe" + "nom\tprix\nCafé\t3\nThé\t2\n".encode("utf-16-le")
    assert detection.detecter(utf16, b"", "export.txt") == "txt"
    assert detection.detecter(utf16, b"", "export") == "tsv"   # texte Unicode d'Excel : séparé par des tabulations
    assert detection.detecter(utf16, b"", "export.csv") == "csv"
    guillemets = b'nom,ville\n"Dupont, Jean",Paris\n"Martin, Paul",Lyon\n'
    assert _detecter(guillemets, "clients.csv") == "csv"
    assert _detecter(guillemets) == "csv"
    assert _detecter(b"prix\n3\n2\n", "une-colonne.csv") == "csv"


def _tiff(balises):
    import fichiers_essai
    return fichiers_essai.tiff(balises)


@pytest.mark.parametrize("contenu,ext", [
    (b"8BPS\x00\x01" + b"\x00" * 40, "psd"),
    (b"\xff\x0a\xfa\x7f" + b"\x00" * 40, "jxl"),
    (b"\x00\x00\x00\x0cJXL \r\n\x87\n" + b"\x00" * 40, "jxl"),
    (b"\x00\x00\x00\x18ftypcrx \x00\x00\x00\x01crx isom" + b"\x00" * 40, "cr3"),
    (b"II*\x00\x10\x00\x00\x00CR\x02\x00" + b"\x00" * 40, "cr2"),
    (_tiff({256: (4, [8]), 50706: (1, [1, 4, 0, 0])}), "dng"),
    (_tiff({271: (2, b"NIKON CORPORATION"), 330: (4, [0])}), "nef"),
    (_tiff({271: (2, b"SONY"), 330: (4, [0])}), "arw"),
    (_tiff({271: (2, b"Nikon"), 256: (4, [8])}), "tiff"),   # scan d'un scanner Nikon : un vrai TIFF, sans image brute
    (_tiff({256: (4, [8])}), "tiff"),
])
def test_photos_raw_et_images_etendues(contenu, ext):
    assert _detecter(contenu) == ext


def test_svg_reconnu_a_sa_racine():
    svg = b'<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"></svg>'
    assert detection.detecter(svg, b"", "dessin.txt") == "svg"
    page = b"<!DOCTYPE html><html><body><svg width='4' height='4'></svg></body></html>"
    assert detection.detecter(page, b"", "page.html") == "html"   # une page qui contient un dessin reste une page


def test_fichiers_ole_selon_leurs_flux():
    import fichiers_essai
    from pathlib import Path
    assert _detecter((Path(__file__).parent / "donnees" / "essai.xls").read_bytes()) == "xls"
    assert _detecter(fichiers_essai.ole({"PowerPoint Document": b"x"})) == "ppt"
    assert _detecter(fichiers_essai.ole({"WordDocument": b"x"})) == "doc"
    assert _detecter(fichiers_essai.ole({"__substg1.0_0037001F": b"x"})) == "msg"
    # un Word qui parle de « Book » (style, police) ou qui contient un tableau Excel reste un Word
    polices = "Book Title\0Franklin Gothic Book\0Workbook\0".encode("utf-16-le")
    assert _detecter(fichiers_essai.ole({"WordDocument": polices})) == "doc"
    avec_excel = {"ObjectPool/Workbook": b"x", "WordDocument": b"x"}
    assert _detecter(fichiers_essai.ole(avec_excel, classe=b"\x06\x09\x02\x00" + b"\x00" * 4 + b"\xc0" + b"\x00" * 6 + b"F")) == "doc"
    assert _detecter(fichiers_essai.ole({"MBD1/WordDocument": b"x", "Workbook": b"x"})) == "xls"


def test_texte_qui_n_est_pas_un_email():
    assert detection.detecter(b"Date: lundi\nlieu: Nancy\n\nRendez-vous.\n", b"", "notes") == "txt"   # un seul en-tête connu
