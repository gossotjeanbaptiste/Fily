"""Markdown et texte vers HTML, PDF et Word ; garde-fous du serveur (une famille ne sort jamais de sa famille)."""
import io
import time

import pytest
from PIL import Image

import formats
from conversion import convertir
from web import creer_app

MD = """# Facture d’été

Un paragraphe avec **du gras**, de l’*italique*, du `code` et un [lien](https://exemple.fr).
Caractères à garder : œ € « guillemets » é à ç.

- premier point
- second point

1. étape un
2. étape deux

- point aéré

- autre point aéré

| Article | Prix |
|---------|------|
| Café    | 3 €  |

```
print("bonjour")
```

> Une citation.

![logo distant](https://exemple.fr/logo.png)
"""
LOCAL = "http://127.0.0.1:47815"


def test_cibles_par_famille():
    assert formats.cibles("md") == ["html", "pdf", "docx", "txt"]
    assert formats.cibles("txt") == ["html", "pdf", "docx", "md"]
    assert formats.cibles("html") == ["pdf", "docx", "md", "txt"] and formats.cibles("docx") == ["html", "pdf", "md", "txt"]
    assert set(formats.cibles("png")) <= set(formats.SORTIES["image"]) and "mp3" not in formats.cibles("png")
    assert "jpg" not in formats.cibles("csv") and "pdf" in formats.cibles("jpg")


def test_markdown_vers_html(tmp_path):
    src = tmp_path / "facture.md"
    src.write_text(MD, encoding="utf-8")
    page = convertir(src, "html", tmp_path).read_text(encoding="utf-8")
    assert "<style>" in page and "<title>Facture d’été</title>" in page
    assert "<table>" in page and "<strong>du gras</strong>" in page


def test_markdown_vers_pdf_garde_les_accents(tmp_path):
    from pypdf import PdfReader
    src = tmp_path / "facture.md"
    src.write_text(MD, encoding="utf-8")
    texte = "".join(p.extract_text() for p in PdfReader(convertir(src, "pdf", tmp_path)).pages)
    for mot in ("Facture", "’", "œ", "€", "«", "é", "premier point", "Café", "[image : logo distant]"):
        assert mot in texte, mot


@pytest.mark.parametrize("adresse", ["http://exemple.test/x.png", "//127.0.0.1/partage/x.png", "file:////127.0.0.1/partage/x.png"])
@pytest.mark.parametrize("balise", ['<IMG SRC="{}">', '<link rel="stylesheet" href="{}">', '<style>@import url("{}");</style>',
                                    "<div style=\"background-image:url('{}')\">a</div>"])
def test_pdf_ne_charge_rien_hors_du_document(tmp_path, monkeypatch, balise, adresse):
    from xhtml2pdf import files
    charges = []
    for classe in (files.NetworkFileUri, files.LocalFileURI, files.LocalProtocolURI):
        monkeypatch.setattr(classe, "extract_data", lambda self: charges.append(self.path))
    src = tmp_path / "piege.md"
    src.write_text("# Titre\n\n" + balise.format(adresse), encoding="utf-8")
    assert convertir(src, "pdf", tmp_path).read_bytes().startswith(b"%PDF")
    assert charges == []


def test_markdown_vers_word(tmp_path):
    from docx import Document
    src = tmp_path / "facture.md"
    src.write_text(MD, encoding="utf-8")
    doc = Document(convertir(src, "docx", tmp_path))
    styles = [(p.style.name, p.text) for p in doc.paragraphs]
    assert ("Heading 1", "Facture d’été") in styles
    assert any(s == "List Bullet" and t == "premier point" for s, t in styles)
    assert any(s == "List Number" and t == "étape un" for s, t in styles)
    assert ("List Bullet", "point aéré") in styles and not any(s.startswith("List") and not t.strip() for s, t in styles)
    assert doc.tables[0].cell(1, 0).text == "Café"
    gras = [r for p in doc.paragraphs for r in p.runs if r.bold]
    assert any(r.text == "du gras" for r in gras)


def test_texte_brut_vers_word(tmp_path):
    from docx import Document
    src = tmp_path / "lettre.txt"
    src.write_text("Bonjour,\n\nCeci est une lettre.\nDeuxième ligne.", encoding="utf-8")
    assert "Ceci est une lettre." in "\n".join(p.text for p in Document(convertir(src, "docx", tmp_path)).paragraphs)


def _poster(client, contenu, nom, cible):
    return client.post("/api/convert", data={"file": (io.BytesIO(contenu), nom), "target": cible}, base_url=LOCAL)


def _attendre(client, jid):
    for _ in range(200):
        t = client.get(f"/api/job/{jid}", base_url=LOCAL).json
        if t["status"] != "working":
            return t
        time.sleep(0.05)


def test_garde_fous_du_serveur():
    client = creer_app().test_client()
    png = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(png, "PNG")
    r = _poster(client, png.getvalue(), "photo.png", "mp3")                      # image -> audio : refusé
    assert r.status_code == 422 and "PNG" in r.json["error"]
    r = _poster(client, b"nom;prix\nCafe;3\nThe;2\n", "faux.png", "xlsx")       # « .png » qui est un CSV
    assert r.status_code == 200 and _attendre(client, r.json["id"])["status"] == "done"
    r = _poster(client, b"PK\x05\x06" + b"\x00" * 18, "archive.zip", "pdf")     # format reconnu mais non pris en charge
    assert r.status_code == 422 and "archive ZIP" in r.json["error"]
    r = _poster(client, png.getvalue(), "IMG_2041", "jpg")                      # sans extension : détecté PNG
    t = _attendre(client, r.json["id"])
    assert t["status"] == "done" and t["name"] == "IMG_2041.jpg"


def test_route_detect():
    client = creer_app().test_client()
    r = client.post("/api/detect", data={"debut": (io.BytesIO(b"# Titre\n\n- a\n- b\n"), "debut"), "name": "notes"},
                    base_url=LOCAL)
    assert r.json["ext"] == "md" and r.json["targets"] == ["md", "html", "pdf", "docx", "txt"] and r.json["declared"] == ""


def test_csv_utf16_vers_json(tmp_path):
    import json
    src = tmp_path / "export.csv"
    src.write_bytes(b"\xff\xfe" + "nom\tprix\nCafé\t3\n".encode("utf-16-le"))
    assert json.loads(convertir(src, "json", tmp_path).read_text(encoding="utf-8")) == [{"nom": "Café", "prix": "3"}]


def test_extension_corrigee():
    client = creer_app().test_client()
    png = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(png, "PNG")
    r = client.post("/api/detect", data={"debut": (io.BytesIO(png.getvalue()), "debut"), "name": "IMG_2041"}, base_url=LOCAL)
    assert r.json["targets"][0] == "png" and r.json["mismatch"]
    r = _poster(client, png.getvalue(), "IMG_2041", "png")
    t = _attendre(client, r.json["id"])
    assert t["status"] == "done" and t["name"] == "IMG_2041.png"
    assert client.get(f"/api/download/{r.json['id']}", base_url=LOCAL).data == png.getvalue()
    zip_sans_ext = b"PK\x05\x06" + b"\x00" * 18
    assert _poster(client, zip_sans_ext, "archive", "zip").status_code == 200            # ZIP sans extension : renommé
    assert _poster(client, png.getvalue(), "photo.png", "png").status_code == 422        # déjà la bonne : rien à faire


def test_serveur_texture_dds_sans_extension():
    client = creer_app().test_client()
    dds = io.BytesIO()
    Image.new("RGBA", (16, 16), (0, 200, 0, 255)).save(dds, "DDS", pixel_format="DXT5")
    r = client.post("/api/detect", data={"debut": (io.BytesIO(dds.getvalue()), "debut"), "name": "T_Herbe"}, base_url=LOCAL)
    assert r.json["ext"] == "dds" and r.json["family"] == "image" and r.json["mismatch"]
    r = _poster(client, dds.getvalue(), "T_Herbe", "png")
    assert r.status_code == 200 and _attendre(client, r.json["id"])["status"] == "done"
    assert _poster(client, dds.getvalue(), "T_Herbe.dds", "mp3").status_code == 422   # une texture reste une image


def test_long_document_vers_markdown_reste_rapide():
    """20 000 paragraphes (environ 1 Mo de HTML) : 16 s quand chaque morceau recollait tout le texte, 0,2 s ensuite."""
    import time
    from conversion import documents
    html = "".join(f"<p>Paragraphe <b>numero</b> {i}.</p>" for i in range(20000))
    debut = time.perf_counter()
    lecteur = documents._HtmlVersMarkdown()
    lecteur.feed(html)
    lecteur.close()
    texte = lecteur.resultat()
    assert time.perf_counter() - debut < 5
    assert texte.startswith("Paragraphe **numero** 0.\n\nParagraphe **numero** 1.")


def test_lien_vers_word_adresse_une_seule_fois():
    """Un lien dont le texte contient du gras : son adresse suit le texte entier, une seule fois."""
    from docx import Document
    from conversion import documents
    doc = Document()
    lecteur = documents._HtmlVersDocx(doc)
    lecteur.feed('<p>Voir <a href="https://exemple.fr">la <b>doc</b> complète</a>. '
                 '<a href="https://exemple.fr">https://exemple.fr</a></p>')
    lecteur.close()
    assert doc.paragraphs[-1].text == "Voir la doc complète (https://exemple.fr). https://exemple.fr"
