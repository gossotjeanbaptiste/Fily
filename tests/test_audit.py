"""Défauts trouvés par l'audit : tableaux, Word, photos."""
import gc
import os

import pytest
from PIL import Image, ImageCms

import conversion
from conversion import convertir, documents, donnees


def test_csv_lignes_inegales_et_long_champ(tmp_path):
    src = tmp_path / "t.csv"
    src.write_text("a;b\n1;2;3\n4\n", encoding="utf-8")
    assert donnees.lire_csv(src) == [{"a": "1", "b": "2", "colonne_3": "3"}, {"a": "4", "b": None, "colonne_3": None}]
    src.write_text("a,b\n" + "x" * 200_000 + ",2\n", encoding="utf-8")
    assert len(donnees.lire_csv(src)[0]["a"]) == 200_000
    src.write_text("", encoding="utf-8")
    assert donnees.lire_csv(src) == []


@pytest.mark.parametrize("texte,attendu", [("nom;ville\nAda;Paris", {"nom": "Ada", "ville": "Paris"}), ("nom\nAda", {"nom": "Ada"}),
                                           ("a\tb\n1\t2", {"a": "1", "b": "2"}), ("a|b\n1|2", {"a": "1", "b": "2"})])
def test_csv_separateur(tmp_path, texte, attendu):
    (tmp_path / "t.csv").write_text(texte, encoding="utf-8")
    assert donnees.lire_csv(tmp_path / "t.csv") == [attendu]


def test_classeur_referme_et_caractere_de_controle(tmp_path):
    donnees.ecrire_xlsx([{"a\x07": "b\x0bc"}], tmp_path / "t.xlsx")
    gc.disable()   # sinon le ramasse-miettes pourrait refermer le classeur à notre place
    try:
        assert donnees.lire_xlsx(tmp_path / "t.xlsx") == [{"a": "bc"}]
        os.remove(tmp_path / "t.xlsx")
    finally:
        gc.enable()


def _numeroter(paragraphe, num, niveau=0):
    pr = paragraphe._p.get_or_add_pPr().get_or_add_numPr()
    pr.get_or_add_numId().val, pr.get_or_add_ilvl().val = num, niveau


def test_word_titre_numerote_listes_et_cellules_fusionnees(tmp_path):
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document()
    formats = {}   # premier numId numéroté, premier numId à puces du modèle
    racine = doc.part.numbering_part.element
    for n in racine.findall(qn("w:num")):
        ref = n.find(qn("w:abstractNumId")).get(qn("w:val"))
        a = next(x for x in racine.findall(qn("w:abstractNum")) if x.get(qn("w:abstractNumId")) == ref)
        formats.setdefault(a.find(qn("w:lvl")).find(qn("w:numFmt")).get(qn("w:val")), int(n.get(qn("w:numId"))))
    _numeroter(doc.add_heading("Chapitre", 1), formats["decimal"])
    _numeroter(doc.add_paragraph("premier"), formats["decimal"])
    _numeroter(doc.add_paragraph("puce"), formats["bullet"])
    _numeroter(doc.add_paragraph("normal"), 0)
    t = doc.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "fusion"
    t.cell(0, 0).merge(t.cell(0, 1))
    doc.save(tmp_path / "t.docx")
    page = convertir(tmp_path / "t.docx", "html", tmp_path).read_text(encoding="utf-8")
    assert "<h1>Chapitre</h1>" in page and page.count("fusion") == 1
    ol, ul = page.index("<ol>"), page.index("<ul>")
    assert ol < page.index("premier") < ul < page.index("puce") and "<p>normal</p>" in page


def test_photo_garde_profil_et_date_sans_le_gps(tmp_path):
    profil = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    exif = Image.Exif()
    exif[0x0112], exif[0x0132] = 6, "2024:05:01 10:00:00"
    exif[0x8769] = {0x9003: "2024:05:01 10:00:00"}
    exif[0x8825] = {1: "N", 2: (48.0, 51.0, 0.0)}
    Image.new("RGB", (40, 20), "red").save(tmp_path / "p.jpg", exif=exif, icc_profile=profil)
    for cible in ("png", "webp", "tiff", "avif"):
        im = Image.open(convertir(tmp_path / "p.jpg", cible, tmp_path))
        e = im.getexif()
        assert im.size == (20, 40) and im.info.get("icc_profile") == profil, cible
        assert e.get_ifd(0x8769)[0x9003] == "2024:05:01 10:00:00" and not e.get_ifd(0x8825) and e.get(0x0112, 1) == 1, cible


def test_image_trop_grande(tmp_path):
    Image.new("L", (10, 16400)).save(tmp_path / "h.png")
    with pytest.raises(conversion.ErreurConversion, match="16383 pixels"):
        convertir(tmp_path / "h.png", "webp", tmp_path)
    assert convertir(tmp_path / "h.png", "jpg", tmp_path).exists()


def test_commentaire_de_cellule_ods_pas_dans_la_valeur():
    from xml.etree import ElementTree
    cellule = ElementTree.fromstring(
        '<t:table-cell xmlns:t="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:x="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        ' xmlns:o="urn:oasis:names:tc:opendocument:xmlns:office:1.0"><o:annotation><x:p>commentaire</x:p></o:annotation><x:p>valeur</x:p></t:table-cell>')
    assert donnees._valeur_ods(cellule, "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}", "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}") == "valeur"


def test_photo_raw_garde_sa_date(tmp_path):
    import fichiers_essai
    for date, attendu in ((b"2024:05:01 10:00:00", "2024:05:01 10:00:00"), (None, None)):
        (tmp_path / "p.dng").write_bytes(fichiers_essai.dng(date=date))
        exif = Image.open(convertir(tmp_path / "p.dng", "jpg", tmp_path)).getexif()
        assert exif.get(0x0132) == exif.get_ifd(0x8769).get(0x9003) == attendu
