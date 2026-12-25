"""Documents bureautiques par LibreOffice : recherche du programme, appel (profil à part, macros coupées), arrêt par la
croix, pages en images, et message clair quand LibreOffice n'est pas installé. LibreOffice est remplacé par un faux
soffice (un script Python) qui écrit un PDF de deux pages ou un DOCX, sauf dans les derniers tests."""
import http.server
import io
import subprocess
import sys
import textwrap
import threading
import time
import zipfile

import docx
import pypdfium2
import pytest
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml.ns import qn
from openpyxl import Workbook
from PIL import Image

import conversion
from conversion import bureautique, convertir
from detection import detecter_fichier
from web._decrire import _decrire

FAUX = textwrap.dedent("""
    import sys, time, pathlib
    from reportlab.pdfgen import canvas
    args = sys.argv[1:]
    pathlib.Path(args[args.index("--outdir") + 1], "..", "appel.txt").resolve().write_text("\\n".join(args), encoding="utf-8")
    source = pathlib.Path(args[-1])
    profil = pathlib.Path(args[0].split("=", 1)[1].replace("file:///", ""))
    assert "DisableMacrosExecution" in (profil / "user" / "registrymodifications.xcu").read_text(encoding="utf-8")
    if "lent" in source.name:
        time.sleep(60)
    sortie = pathlib.Path(args[args.index("--outdir") + 1])
    sortie.mkdir(parents=True, exist_ok=True)
    if args[args.index("--convert-to") + 1] == "docx":
        import docx
        docx.Document().save(str(sortie / (source.stem + ".docx")))
        sys.exit()
    c = canvas.Canvas(str(sortie / (source.stem + ".pdf")), pagesize=(300, 200))
    for page in ("Rapport", "Annexe"):
        c.drawString(20, 100, page)
        c.showPage()
    c.save()
""")


@pytest.fixture
def faux_soffice(tmp_path, monkeypatch):
    script = tmp_path / "faux_soffice.py"
    script.write_text(FAUX, encoding="utf-8")
    lanceur = tmp_path / "soffice.cmd"
    lanceur.write_text(f'@"{sys.executable}" "{script}" %*\n', encoding="utf-8")
    monkeypatch.setattr(bureautique, "soffice_exe", lambda: str(lanceur))
    return lanceur


@pytest.fixture
def document(tmp_path):
    chemin = tmp_path / "travail" / "rapport.odt"
    chemin.parent.mkdir()
    chemin.write_bytes(b"PK\x03\x04 mimetypeapplication/vnd.oasis.opendocument.text")
    return chemin


def test_en_pdf_avec_un_profil_a_part(faux_soffice, document):
    sortie = convertir(document, "pdf", document.parent)
    assert sortie.name == "rapport.pdf" and sortie.read_bytes().startswith(b"%PDF")
    assert [f.name for f in document.parent.iterdir()] == ["rapport.odt", "rapport.pdf"]   # profil et PDF temporaire partis


def test_en_images(faux_soffice, document):
    sortie = convertir(document, "png", document.parent)
    with zipfile.ZipFile(sortie) as z:
        assert z.namelist() == ["page-001.png", "page-002.png"]
    assert not list(document.parent.glob("*.libreoffice.pdf"))


def test_ancien_word_en_word_recent(faux_soffice, document):
    sortie = convertir(document, "docx", document.parent)
    assert sortie.name == "rapport.docx" and detecter_fichier(sortie, "sans_nom") == "docx"
    assert [f.name for f in document.parent.iterdir()] == ["rapport.docx", "rapport.odt"]


def test_word_et_classeur_en_pdf_par_libreoffice(faux_soffice, tmp_path):
    docx.Document().save(tmp_path / "lettre.docx")
    Workbook().save(tmp_path / "comptes.xlsx")
    for nom in ("lettre.docx", "comptes.xlsx"):
        with pypdfium2.PdfDocument(convertir(tmp_path / nom, "pdf", tmp_path)) as pdf:
            assert len(pdf) == 2   # celles du faux LibreOffice
    assert _decrire("docx", "lettre.docx")["notes"] is None   # la mise en page est gardée : rien à signaler
    assert "pdf" in _decrire("xlsx", "comptes.xlsx")["targets"] and "pdf" not in _decrire("csv", "comptes.csv")["targets"]


def test_la_croix_arrete_libreoffice(faux_soffice, tmp_path):
    lent = tmp_path / "travail" / "lent.odt"
    lent.parent.mkdir()
    lent.write_bytes(b"x")
    appels = []

    def avancer(p):
        appels.append(p)
        if len(appels) > 3:
            raise conversion.ErreurConversion("Retiré de la liste.")
    debut = time.monotonic()
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        bureautique.lancer_libreoffice(lent, lent.parent, avancer)
    assert time.monotonic() - debut < 20   # le faux LibreOffice dormait 60 s


def test_sans_libreoffice(monkeypatch, document, tmp_path):
    monkeypatch.setattr(bureautique, "soffice_exe", lambda: None)
    assert _decrire("odt", "rapport.odt")["error"] == bureautique.ABSENT
    with pytest.raises(conversion.ErreurConversion, match="libreoffice.org"):
        convertir(document, "pdf", tmp_path)
    # un Word devient quand même un PDF, sans sa mise en page : Fily le dit ; un classeur n'a pas ce choix
    word = _decrire("docx", "lettre.docx")
    assert "pdf" in word["targets"] and "LibreOffice" in word["notes"]["pdf"]
    assert _decrire("xlsx", "comptes.xlsx")["targets"] == ["csv", "json"]


def test_trouve_dans_program_files(monkeypatch, tmp_path):
    exe = tmp_path / "LibreOffice" / "program" / "soffice.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    import winreg
    monkeypatch.setattr(winreg, "QueryValue", lambda *a: (_ for _ in ()).throw(OSError()))
    for variable in ("PROGRAMFILES(X86)", "PROGRAMW6432"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("PROGRAMFILES", str(tmp_path))
    assert bureautique.soffice_exe() == str(exe)


@pytest.mark.parametrize("contenu,ext", [
    (b"{\\rtf1\\ansi Bonjour}", "rtf"),
    (b"PK\x03\x04" + b"\x00" * 26 + b"mimetypeapplication/vnd.oasis.opendocument.presentation", "odp"),
    (b"PK\x03\x04" + b"\x00" * 26 + b"ppt/presentation.xml", "pptx"),
])
def test_reconnus_et_dans_la_famille(contenu, ext):
    import detection
    import formats
    assert detection.detecter(contenu, contenu, "sans_nom") == ext and formats.famille(ext) == "bureautique"


# Le vrai LibreOffice, s'il est installé (il l'est sur GitHub). Il fabrique d'abord les documents, de deux pages chacun.
TEXTE = ('<html><body><h1>Rapport</h1><p>Réunion du <b>11 décembre</b>.</p>'
         '<p style="page-break-before: always">Annexe</p></body></html>')
DIAPOS = ('<?xml version="1.0" encoding="UTF-8"?><office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
          ' xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
          ' xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" office:version="1.2"'
          ' office:mimetype="application/vnd.oasis.opendocument.presentation"><office:body><office:presentation>'
          + "".join('<draw:page><draw:frame svg:width="20cm" svg:height="3cm" svg:x="2cm" svg:y="2cm"><draw:text-box>'
                    f'<text:p>{t}</text:p></draw:text-box></draw:frame></draw:page>' for t in ("Rapport", "Annexe"))
          + '</office:presentation></office:body></office:document>')
FILTRES = {"doc": "doc:MS Word 97", "odt": "odt:writer8", "rtf": "rtf:Rich Text Format", "pptx": "pptx", "odp": "odp"}


@pytest.fixture(scope="module")
def vrais_documents(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("documents")
    (dossier / "texte.html").write_text(TEXTE, encoding="utf-8")
    (dossier / "diapos.fodp").write_text(DIAPOS, encoding="utf-8")
    for ext, filtre in FILTRES.items():
        source, lecture = ("diapos.fodp", []) if ext in ("pptx", "odp") else ("texte.html", ["--infilter=HTML (StarWriter)"])
        subprocess.run([bureautique.soffice_exe(), f"-env:UserInstallation={(dossier / 'profil').as_uri()}", "--headless", *lecture,
                        "--convert-to", filtre, "--outdir", str(dossier), str(dossier / source)],
                       check=True, capture_output=True, timeout=120)
    return {ext: next(dossier.glob(f"*.{ext}")) for ext in FILTRES}


@pytest.mark.skipif(bureautique.soffice_exe() is None, reason="LibreOffice non installé")
@pytest.mark.parametrize("cible", ["pdf", "png", "jpg", "webp"])
@pytest.mark.parametrize("ext", FILTRES)
def test_vrai_libreoffice(vrais_documents, tmp_path, ext, cible):
    source = vrais_documents[ext]
    assert detecter_fichier(source, "sans_nom") == ext
    sortie = convertir(source, cible, tmp_path)
    if cible == "pdf":
        with pypdfium2.PdfDocument(sortie) as pdf:
            textes = [page.get_textpage().get_text_range() for page in pdf]
        assert len(textes) == 2 and "Rapport" in textes[0] and "Annexe" in textes[1]
        return
    with zipfile.ZipFile(sortie) as z:
        assert z.namelist() == [f"page-001.{cible}", f"page-002.{cible}"]
        for nom in z.namelist():
            with Image.open(io.BytesIO(z.read(nom))) as page:   # une page blanche n'aurait qu'une couleur
                assert min(page.size) > 500 and len(set(page.convert("L").getextrema())) == 2


@pytest.mark.skipif(bureautique.soffice_exe() is None, reason="LibreOffice non installé")
@pytest.mark.parametrize("ext", ["doc", "odt", "rtf"])
def test_vrai_ancien_word_en_docx(vrais_documents, tmp_path, ext):
    texte = [p.text for p in docx.Document(convertir(vrais_documents[ext], "docx", tmp_path)).paragraphs]
    assert "Rapport" in texte and "Réunion du 11 décembre." in texte and "Annexe" in texte


# LibreOffice réglé pour suivre les liens des documents d'un dossier (il faut les deux réglages) : le contraire de Fily
CONFIANT = """<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="SecureURL" oor:op="fuse"><value><it>{}</it></value></prop></item>
<item oor:path="/org.openoffice.Office.Writer/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>2</value></prop></item>
</oor:items>"""


@pytest.mark.skipif(bureautique.soffice_exe() is None, reason="LibreOffice non installé")
@pytest.mark.parametrize("confiant", [True, False])
def test_vrai_word_piege_ne_contacte_aucun_serveur(tmp_path, monkeypatch, confiant):
    """Une image du Word est sur un serveur : LibreOffice irait la chercher, mais pas avec les réglages de Fily."""
    appels = []

    class Serveur(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            appels.append(self.path)
            self.send_error(404)
        do_HEAD = do_OPTIONS = do_PROPFIND = do_GET

        def log_message(self, *a):
            pass
    image = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(image, "PNG")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Serveur) as serveur:
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        doc = docx.Document()
        doc.add_picture(image)
        dessin = doc.element.body.xpath(".//a:blip")[0]
        del dessin.attrib[qn("r:embed")]
        lien = f"http://127.0.0.1:{serveur.server_port}/pixel.png"
        dessin.set(qn("r:link"), doc.part.relate_to(lien, RELATIONSHIP_TYPE.IMAGE, is_external=True))
        doc.save(tmp_path / "piege.docx")
        if confiant:
            monkeypatch.setattr(bureautique, "REGLAGES", CONFIANT.format(tmp_path.as_uri()))
        assert convertir(tmp_path / "piege.docx", "pdf", tmp_path).read_bytes().startswith(b"%PDF")
        serveur.shutdown()
    assert bool(appels) is confiant
