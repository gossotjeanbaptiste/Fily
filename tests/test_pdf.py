"""PDF en entrée : pages en images (zip au-delà d'une page), texte, Word ; PDF protégé ou sans texte."""
import zipfile

import docx
import pytest
from PIL import Image
from reportlab.pdfgen import canvas

import conversion
from conversion import convertir
from detection import detecter_fichier


def _pdf(chemin, pages, **options):
    """PDF de reportlab : une page par texte de pages (un texte vide fait une page blanche)."""
    c = canvas.Canvas(str(chemin), pagesize=(300, 200), **options)
    for texte in pages:
        for i, ligne in enumerate(texte.split("\n")):
            c.drawString(20, 170 - 20 * i, ligne)
        c.showPage()
    c.save()
    return chemin


@pytest.fixture
def deux_pages(tmp_path):
    return _pdf(tmp_path / "rapport.pdf", ["Compte rendu\nBudget valide", "Seconde page"])


def test_reconnu_et_ses_sorties(deux_pages):
    import formats
    assert detecter_fichier(deux_pages, "rapport.bin") == "pdf"
    assert formats.cibles("pdf") == ["png", "jpg", "webp", "txt", "docx"]


@pytest.mark.parametrize("cible", ["png", "jpg", "webp"])
def test_pages_en_images_dans_un_zip(deux_pages, tmp_path, cible):
    sortie = convertir(deux_pages, cible, tmp_path)
    assert sortie.name == "rapport.zip"
    with zipfile.ZipFile(sortie) as z:
        assert z.namelist() == [f"page-001.{cible}", f"page-002.{cible}"]
        with z.open(f"page-001.{cible}") as f:
            assert Image.open(f).size == (625, 417)   # 300 x 200 points à 150 dpi


def test_une_seule_page_donne_l_image(tmp_path):
    sortie = convertir(_pdf(tmp_path / "seule.pdf", ["Bonjour"]), "png", tmp_path)
    assert sortie.name == "seule.png" and Image.open(sortie).format == "PNG"


def test_formulaire_rempli_visible_sur_l_image(tmp_path):
    c = canvas.Canvas(str(tmp_path / "formulaire.pdf"), pagesize=(300, 200))
    c.drawString(20, 170, "Nom")
    c.acroForm.textfield(name="nom", x=20, y=80, width=200, height=30, value="LOVELACE", borderWidth=0, fillColor=None)
    c.save()
    with Image.open(convertir(tmp_path / "formulaire.pdf", "png", tmp_path)) as image:
        assert image.convert("L").crop((45, 190, 450, 245)).getextrema()[0] < 100   # la valeur écrite dans le champ


def test_texte_et_word(deux_pages, tmp_path):
    texte = convertir(deux_pages, "txt", tmp_path).read_text(encoding="utf-8")
    assert "Compte rendu\nBudget valide" in texte and "Seconde page" in texte
    paragraphes = [p.text for p in docx.Document(convertir(deux_pages, "docx", tmp_path)).paragraphs]
    assert [p for p in paragraphes if p] == ["Compte rendu", "Budget valide", "_" * 40, "Seconde page"]   # un trait entre les pages


def test_protege_par_mot_de_passe(tmp_path):
    from reportlab.lib.pdfencrypt import StandardEncryption
    protege = _pdf(tmp_path / "secret.pdf", ["Secret"], encrypt=StandardEncryption("motdepasse", canPrint=0))
    with pytest.raises(conversion.ErreurConversion, match="mot de passe"):
        convertir(protege, "png", tmp_path)


def test_scan_sans_texte(tmp_path):
    blanc = _pdf(tmp_path / "scan.pdf", [""])
    with pytest.raises(conversion.ErreurConversion, match="pas de texte"):
        convertir(blanc, "txt", tmp_path)


def test_retire_pendant_le_rendu(deux_pages, tmp_path):
    def abandon(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        conversion.convertir(deux_pages, "png", tmp_path, abandon)
