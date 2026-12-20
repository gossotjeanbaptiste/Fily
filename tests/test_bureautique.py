"""Documents bureautiques par LibreOffice : recherche du programme, appel (profil à part, macros coupées), arrêt par la
croix, pages en images, et message clair quand LibreOffice n'est pas installé. LibreOffice est remplacé par un faux
soffice (un script Python) qui écrit un PDF de deux pages."""
import sys
import textwrap
import time
import zipfile

import pytest

import conversion
from conversion import bureautique, convertir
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
