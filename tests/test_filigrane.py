"""Page Filigrane : un texte ou un logo posé sur des copies d'images et de PDF."""
import io
import time
import zipfile

import pypdfium2
import pytest
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from reportlab.pdfgen import canvas

import conversion
import web
from conversion import filigrane

REGLAGES = {"texte": "Copie pour location", "position": "partout", "opacite": 40, "taille": 5}


@pytest.fixture
def client(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _image(format="PNG", taille=(600, 400), couleur="white", mode="RGB", **options):
    octets = io.BytesIO()
    Image.new(mode, taille, couleur).save(octets, format, **options)
    return octets.getvalue()


def _pdf(pages=1, taille=(300, 400), rotation=0, cadre=None):
    octets = io.BytesIO()
    c = canvas.Canvas(octets, pagesize=taille)
    for i in range(pages):
        c.drawString(20, 20, f"Page {i}")
        c.showPage()
    c.save()
    w = PdfWriter(clone_from=PdfReader(octets))
    for page in w.pages:
        page.rotate(rotation)
        if cadre:
            page.cropbox = RectangleObject(cadre)
    octets = io.BytesIO()
    w.write(octets)
    return octets.getvalue()


def _ajouter(client, contenu, nom="a.png", **champs):
    return client.post("/api/filigrane/ajouter", data={"file": (io.BytesIO(contenu), nom), **champs})


def _creer(client, *fichiers, **reglages):
    """(tâche finie, octets) pour des (contenu, nom) déposés."""
    ids = [_ajouter(client, *f).json["id"] for f in fichiers]
    r = client.post("/api/filigrane/creer", json={"ids": ids, **REGLAGES, **reglages})
    assert r.status_code == 200, r.json
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{r.json['id']}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done", tache
    return tache, client.get(f"/api/download/{r.json['id']}").data


def _traces(im, fond="white"):
    """Cadre de ce qui a changé sur un fond uni."""
    return ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, fond)).convert("L").point(lambda v: 255 * (v > 12)).getbbox()


@pytest.mark.parametrize("format, nom, attendu", [("PNG", "a.png", "PNG"), ("JPEG", "a.jpg", "JPEG"), ("WEBP", "a.webp", "WEBP"), ("TIFF", "a.tif", "TIFF"),
                                                  ("BMP", "a.bmp", "BMP"), ("AVIF", "a.avif", "AVIF"), ("ICO", "a.ico", "PNG"), ("HEIF", "a.heic", "JPEG")])
def test_image_garde_son_format(client, format, nom, attendu):
    mode, couleur = ("RGBA", (0, 0, 0, 0)) if format == "ICO" else ("RGB", "white")
    tache, octets = _creer(client, (_image(format, (128, 128), couleur, mode), nom))
    im = Image.open(io.BytesIO(octets))
    assert im.format == attendu and im.size == (128, 128) and tache["name"].startswith("a-filigrane.")
    assert im.getchannel("A").getextrema()[1] > 0 if attendu == "PNG" and format == "ICO" else _traces(im)


def test_positions(client):
    """Partout touche les quatre bords, au centre reste au milieu, dans le coin reste en bas à droite."""
    cadres = {}
    for position in filigrane.POSITIONS:
        _, octets = _creer(client, (_image(), "a.png"), position=position)
        cadres[position] = _traces(Image.open(io.BytesIO(octets)))
    g, h, d, b = cadres["partout"]
    assert g < 20 and h < 20 and d > 580 and b > 380
    g, h, d, b = cadres["centre"]
    assert abs((g + d) / 2 - 300) < 6 and abs((h + b) / 2 - 200) < 6 and d - g < 300
    g, h, d, b = cadres["coin"]
    assert g > 300 and h > 300 and 570 < d <= 600 and 370 < b <= 400


@pytest.mark.parametrize("couleur", ["white", "black"])
def test_visible_sur_clair_comme_sur_sombre_et_opacite(client, couleur):
    def force(opacite):
        im = Image.open(io.BytesIO(_creer(client, (_image(couleur=couleur), "a.png"), opacite=opacite)[1]))
        return ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, couleur)).convert("L").getextrema()[1]
    assert 15 < force(20) < force(80)


@pytest.mark.parametrize("position", ["centre", "coin"])
def test_texte_trop_long_reduit_pour_tenir(position):
    toile = Image.new("RGBA", (300, 200), "white")
    filigrane._poser(toile, position, texte="W" * 100, logo=None, opacite=100, taille=20)
    g, h, d, b = _traces(toile)
    assert g > 3 and h > 3 and d < 297 and b < 197


def test_logo_pose_avec_sa_transparence(client):
    logo = Image.new("RGBA", (100, 50), (0, 0, 0, 0))
    logo.paste((255, 0, 0, 255), (50, 0, 100, 50))   # seule la moitié droite est visible
    octets = io.BytesIO()
    logo.save(octets, "PNG")
    jid = _ajouter(client, octets.getvalue(), "logo.png", logo="1").json["id"]
    _, octets = _creer(client, (_image(), "a.png"), texte=None, logo=jid, position="centre", opacite=100, taille=5)
    im = Image.open(io.BytesIO(octets)).convert("RGB")
    assert im.getpixel((280, 200)) == (255, 255, 255) and im.getpixel((320, 200)) == (255, 0, 0)
    assert client.post("/api/filigrane/creer", json={"ids": [jid], **REGLAGES}).status_code == 409   # un logo n'est pas un fichier à marquer


def test_lettres_du_monde_et_caractere_inconnu():
    for texte in ("Été Łódź Привет", "見本"):
        assert filigrane._police(texte, 20).getbbox(texte)[2] > 0
    with pytest.raises(conversion.ErreurConversion, match="police"):
        filigrane._police("\U0010fffe", 20)


def test_sans_les_polices_de_windows(monkeypatch, tmp_path):
    monkeypatch.setenv("SYSTEMROOT", str(tmp_path))
    assert filigrane._police("Copie", 20).getbbox("Copie")[2] > 0


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_pdf_filigrane_droit_dans_le_cadre_visible(client, rotation):
    """Page tournée et rognée : le filigrane reste en bas à droite de ce qu'on voit, et le texte de la page reste du texte."""
    tache, octets = _creer(client, (_pdf(2, rotation=rotation, cadre=(50, 60, 250, 360)), "bail.pdf"), position="coin", opacite=100)
    assert tache["name"] == "bail-filigrane.pdf"
    lu = PdfReader(io.BytesIO(octets))
    assert [p.extract_text().strip() for p in lu.pages] == ["Page 0", "Page 1"] and lu.pages[0].rotation == rotation
    with pypdfium2.PdfDocument(octets) as doc:
        im = doc[1].render(scale=2).to_pil()
    g, h, d, b = _traces(im)
    assert im.size == ((400, 600) if rotation % 180 == 0 else (600, 400))
    assert g > im.width * .3 and h > im.height * .85 and im.width - 30 < d <= im.width and b <= im.height
    assert d - g > 3 * (b - h)   # à l'horizontale


def test_pdf_calque_ecrit_une_seule_fois(client):
    un, cent = (len(_creer(client, (_pdf(n), "a.pdf"))[1]) - len(_pdf(n)) for n in (1, 100))
    assert 0 < un and cent < un * 2


def test_apercu_pareil_que_la_copie(client):
    for contenu, nom in ((_image(taille=(2400, 1200)), "a.png"), (_pdf(), "a.pdf")):
        jid = _ajouter(client, contenu, nom).json["id"]
        r = client.post("/api/filigrane/apercu", json={"id": jid, "page": 0, **REGLAGES})
        vue = Image.open(io.BytesIO(r.data)).convert("RGB")
        _, octets = _creer(client, (contenu, nom))
        if nom == "a.pdf":
            with pypdfium2.PdfDocument(octets) as doc:
                copie = doc[0].render(scale=4).to_pil().convert("RGB")
        else:
            copie = Image.open(io.BytesIO(octets)).convert("RGB")
        petites = [im.resize((30, 30), Image.Resampling.BOX) for im in (vue, copie)]   # au pixel près, l'arrondi des positions diffère
        assert ImageChops.difference(*petites).convert("L").getextrema()[1] < 25


def test_plusieurs_fichiers_dans_un_zip_sans_nom_en_double(client):
    tache, octets = _creer(client, (_image(), "a.png"), (_image(), "A.png"), (_pdf(), "a.pdf"))
    assert tache["name"] == "filigranes.zip"
    with zipfile.ZipFile(io.BytesIO(octets)) as z:
        assert z.namelist() == ["a-filigrane.png", "A-filigrane (2).png", "a-filigrane.pdf"] and z.testzip() is None


def test_copie_sans_position_gps(client):
    exif = Image.Exif()
    exif[0x8825] = {1: "N", 2: (48.0, 51.0, 0.0)}
    exif[0x0132] = "2026:01:02 03:04:05"
    _, octets = _creer(client, (_image("JPEG", exif=exif), "a.jpg"))
    garde = Image.open(io.BytesIO(octets)).getexif()
    assert not garde.get_ifd(0x8825) and garde[0x0132] == "2026:01:02 03:04:05"


@pytest.mark.parametrize("contenu, nom, message", [
    (b"a;b\n1;2\n", "a.csv", "image ou un PDF"), (b"\x89PNG\r\n\x1a\n" + b"x" * 50, "a.png", "illisible"), (b"%PDF-1.4 rien", "a.pdf", "PDF"),
    (_image("GIF", save_all=True, append_images=[Image.new("RGB", (600, 400), "red")]), "a.gif", "image fixe")], ids=["tableau", "png abimé", "pdf abimé", "gif animé"])
def test_fichiers_refuses(client, contenu, nom, message):
    r = _ajouter(client, contenu, nom)
    assert r.status_code == 422 and message in r.json["error"]
    assert not web.TACHES and [d for d in web.TRAVAIL.iterdir() if d.is_dir()] == []


def test_pdf_protege_et_logo_qui_n_est_pas_une_image(client):
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(_pdf())))
    w.encrypt("secret", algorithm="AES-256")
    octets = io.BytesIO()
    w.write(octets)
    assert "mot de passe" in _ajouter(client, octets.getvalue(), "a.pdf").json["error"]
    assert "logo" in _ajouter(client, _pdf(), "a.pdf", logo="1").json["error"]
    assert client.post("/api/filigrane/ajouter").status_code == 400


@pytest.mark.parametrize("change", [{"position": "ailleurs"}, {"opacite": 0}, {"opacite": True}, {"opacite": 101}, {"taille": 1}, {"taille": 21}, {"taille": "5"},
                                    {"texte": "  "}, {"texte": 5}, {"texte": None}, {"texte": "a" * 101}, {"logo": "inconnu"}, {"logo": 3}])
def test_reglages_invalides(client, change):
    jid = _ajouter(client, _image()).json["id"]
    for route, corps in (("apercu", {"id": jid, "page": 0}), ("creer", {"ids": [jid]})):
        assert client.post(f"/api/filigrane/{route}", json={**corps, **REGLAGES, **change}).status_code == 400


def test_demandes_illisibles_ou_fichier_retire(client):
    jid = _ajouter(client, _image()).json["id"]
    apercu, creer = (lambda c, r=r: client.post(f"/api/filigrane/{r}", json=c).status_code for r in ("apercu", "creer"))
    assert [apercu({"id": jid, "page": p, **REGLAGES}) for p in (1, -1, "0", None)] == [400] * 4
    assert [creer({"ids": i, **REGLAGES}) for i in ([], None, [3])] == [400] * 3
    assert client.delete(f"/api/job/{jid}").status_code == 204
    assert apercu({"id": jid, "page": 0, **REGLAGES}) == 409 and creer({"ids": [jid], **REGLAGES}) == 409 and apercu([]) == 409


def test_pdf_que_pypdf_ne_sait_pas_reecrire(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"%PDF-1.4\n")
    with pytest.raises(conversion.ErreurConversion, match="abîmé"):
        filigrane._sur_pdf(tmp_path / "a.pdf", tmp_path / "b", lambda p: None, **{**REGLAGES, "logo": None})
