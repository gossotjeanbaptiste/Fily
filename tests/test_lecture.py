"""Page Texte : lire une image ou un PDF scanné, corriger, et en faire un PDF, un Word ou un texte."""
import io
import json
import time

import pytest
from PIL import Image, ImageDraw, ImageFont

import web
from conversion import lecture, pdf

FACTURE = ["GARAGE DU PONT", "12 rue des Tilleuls, Épinal", "", "Vidange + filtre à huile", "Plaquettes avant", "Total TTC"]
PRIX = {3: "89,00", 4: "124,50", 5: "213,50"}


def _langue():
    try:
        return next((l["code"] for l in lecture.langues() if l["code"].startswith("fr")), None)
    except Exception:
        return None


LANGUE = _langue()
avec_moteur = pytest.mark.skipif(not LANGUE, reason="Windows n'a pas la lecture en français sur ce PC")


def _facture():
    im = Image.new("RGB", (1200, 700), "white")
    dessin, police = ImageDraw.Draw(im), ImageFont.truetype("arial.ttf", 40)
    for i, ligne in enumerate(FACTURE):
        dessin.text((80, 60 + 80 * i), ligne, font=police, fill="#222")
        dessin.text((950, 60 + 80 * i), PRIX.get(i, ""), font=police, fill="#222")
    return im


def _pdf(chemin, tour=0, cadre=False):
    """La facture en PDF, tournée par une note comme le fait un scanner, et rognée (cadre)."""
    from pypdf import PdfWriter
    from pypdf.generic import RectangleObject
    brut = io.BytesIO()
    im = _facture().rotate(tour, expand=True)   # la note la remettra droite
    im.save(brut, "PDF", resolution=150)
    w = PdfWriter(clone_from=brut)
    page = w.pages[0]
    if cadre:
        page.cropbox = RectangleObject((20, 10, float(page.mediabox.right), float(page.mediabox.top)))
    page.rotate(tour)
    w.write(chemin)
    return chemin


def _places(chemin):
    """{mot: (x, y)} de 0 à 1 depuis le haut, dans la page telle qu'on la voit."""
    doc = pdf._ouvrir(chemin)
    try:
        page, texte = doc[0], doc[0].get_textpage()
        largeur, hauteur = page.get_size()
        gauche, bas = page.get_cropbox()[:2]
        trouve = {}
        for mot in ("GARAGE", "124,50", "Total"):
            cherche = texte.search(mot)
            if (ou := cherche.get_next()) is not None:
                x1, y1, x2, y2 = texte.get_charbox(ou[0])
                trouve[mot] = ((x1 - gauche) / largeur, 1 - ((y1 + y2) / 2 - bas) / hauteur)
        return trouve
    finally:
        pdf._fermer(doc)


def test_rangees_prix_a_cote_de_leur_libelle():
    libelles = [[(10, 10, 80, 10, "Vidange")], [(10, 25, 80, 10, "Plaquettes"), (95, 25, 30, 10, "avant")], [(10, 80, 50, 10, "Total")]]
    prix = [[(300, 11, 40, 10, "89,00")], [(300, 26, 40, 10, "124,50")], [(300, 81, 40, 10, "213,50")]]
    colonne = [[(300, 40, 20, 10, m) for m in "une longue ligne de journal".split()]]
    textes = lambda r: [" ".join(b[4] for b in rangee) for rangee in r]   # noqa: E731
    assert textes(lecture._en_rangees(libelles + prix)) == ["Vidange 89,00", "Plaquettes avant 124,50", "", "Total 213,50"]
    assert "une longue ligne de journal" in textes(lecture._en_rangees([[(10, 40, 90, 10, "Gauche")], *colonne]))


def test_corrections_gardent_leur_place():
    rangees = [[(0.1, 0.1, 0.2, 0.02, "Garnge"), (0.7, 0.1, 0.1, 0.02, "89,00")], [], [(0.1, 0.3, 0.2, 0.02, "Total")]]
    assert lecture._aligner(rangees, "Garnge  89,00\n\nTotal") == [*rangees[0], *rangees[2]]
    blocs = lecture._aligner(rangees, "Garage 89,00\n\nTotal\nMerci")
    assert [b[4] for b in blocs] == ["Garage 89,00", "Total", "Merci"]
    assert blocs[0][:2] == (0.1, 0.1) and blocs[0][2] == pytest.approx(0.7) and blocs[2][1] == 0.3
    assert [b[4] for b in lecture._aligner(rangees, "Total")] == ["Total"]
    assert lecture._aligner([], "Écrit à la main")[0][4] == "Écrit à la main"


@avec_moteur
@pytest.mark.parametrize("tour, cadre", [(0, False), (90, False), (180, False), (270, False), (0, True), (90, True)])
def test_pdf_scanne_devient_selectionnable(tmp_path, tour, cadre):
    source = _pdf(tmp_path / "scan.pdf", tour, cadre)
    lu = lecture.lire_texte(source, tmp_path, lambda p: None, LANGUE)
    [page] = json.loads(lu.read_text(encoding="utf-8"))
    assert "Épinal" in page["texte"] and "Plaquettes avant  124,50" in page["texte"], page["texte"]
    corrige = page["texte"].replace("GARAGE DU PONT", "GARAGE DES PONTS")
    sortie = lecture.creer_texte(source, tmp_path, lambda p: None, [page], [corrige], "pdf", "scan")
    places = _places(sortie)
    rogne_x, rogne_y = {(0, True): (20, 0), (90, True): (10, 20)}.get((tour, cadre), (0, 0))   # points perdus à gauche et en haut
    bas = 10 if cadre and not tour else 0
    for mot, (x, y) in {"GARAGE": (80, 85), "124,50": (950, 405), "Total": (80, 485)}.items():
        x, y = (x * 0.48 - rogne_x) / (576 - rogne_x), (y * 0.48 - rogne_y) / (336 - rogne_y - bas)   # 0,48 : pixels à 150 DPI en points
        assert places[mot] == (pytest.approx(x, abs=0.02), pytest.approx(y, abs=0.02)), (mot, places)
    doc = pdf._ouvrir(sortie)
    assert "GARAGE DES PONTS" in pdf._texte_des_pages(doc, lambda p: None)[0]
    vue = pdf._image(doc, 0, cote=400).convert("L")
    pdf._fermer(doc)
    doc = pdf._ouvrir(source)
    from PIL import ImageChops, ImageStat
    assert ImageStat.Stat(ImageChops.difference(vue, pdf._image(doc, 0, cote=400).convert("L").resize(vue.size))).mean[0] < 3   # texte invisible
    pdf._fermer(doc)


def test_page_qui_a_deja_son_texte(tmp_path, monkeypatch):
    from reportlab.pdfgen import canvas
    source = tmp_path / "vrai.pdf"
    c = canvas.Canvas(str(source))
    c.drawString(50, 700, "Un vrai texte, deja lisible dans ce document, et bien assez long pour le savoir.")
    c.save()
    monkeypatch.setattr(lecture, "_reconnaitre", lambda *a: pytest.fail("rien à lire"))
    lu = lecture.lire_texte(source, tmp_path, lambda p: None, "fr")
    [page] = json.loads(lu.read_text(encoding="utf-8"))
    assert page["rangees"] is None and page["texte"].startswith("Un vrai texte")
    lecture.creer_texte(source, tmp_path, lambda p: None, [page], [page["texte"]], "pdf", "vrai")
    doc = pdf._ouvrir(tmp_path / "resultat.pdf")
    assert pdf._texte_des_pages(doc, lambda p: None)[0].count("Un vrai texte") == 1
    pdf._fermer(doc)


@pytest.fixture
def client():
    with web.creer_app().test_client() as c:
        yield c


def _fini(client, reponse):
    assert reponse.status_code == 200, reponse.get_json()
    jid = reponse.get_json()["id"]
    for _ in range(300):
        t = client.get(f"/api/job/{jid}").get_json()
        if t["status"] != "working":
            return jid, t
        time.sleep(0.05)


def test_routes(client, monkeypatch):
    monkeypatch.setattr(lecture, "langues", lambda: [{"code": "fr-FR", "nom": "Français (France)"}])
    monkeypatch.setattr(lecture, "_reconnaitre", lambda dossier, langue, page_lue: page_lue() or {
        "00000": [[(100, 100, 300, 40, "Épinal")], [(100, 200, 300, 40, "<b>")]]})
    assert client.get("/api/texte/langues").get_json()[0]["code"] == "fr-FR"
    photo = io.BytesIO()
    _facture().save(photo, "PNG")
    photo.seek(0)
    recu = client.post("/api/pdf/ajouter", data={"file": (photo, "ma facture.png")}).get_json()["id"]
    assert client.get(f"/api/pdf/vignette/{recu}/0?grand=1").status_code == 200
    lu, t = _fini(client, client.post("/api/texte/lire", json={"id": recu, "langue": "fr-FR"}))
    assert t["status"] == "done" and lu not in [j["id"] for j in client.get("/api/jobs").get_json()]   # une lecture ne se reprend pas
    assert client.get(f"/api/texte/lu/{lu}").get_json() == [{"texte": "Épinal\n\n<b>", "deja": False}]
    demande = lambda **d: client.post("/api/texte/creer", json={"id": recu, "lu": lu, "textes": ["Épinal\n<b>"], "format": "txt", **d})   # noqa: E731
    jid, t = _fini(client, demande())
    assert t["name"] == "ma facture.txt" and client.get(f"/api/download/{jid}").data.decode().split() == ["Épinal", "<b>"]
    jid, t = _fini(client, demande(format="docx"))
    from docx import Document
    assert "<b>" in Document(io.BytesIO(client.get(f"/api/download/{jid}").data)).paragraphs[0].text
    jid, t = _fini(client, demande(format="pdf"))
    assert t["status"] == "done" and t["name"] == "ma facture-texte.pdf", t
    for mauvais in ({"format": "exe"}, {"textes": []}, {"textes": [3]}, {"textes": "a"}):
        assert demande(**mauvais).status_code == 400
    assert demande(id="x").status_code == 409 and demande(lu=recu).status_code == 409
    assert client.post("/api/texte/lire", json={"id": recu, "langue": "-Sortie x"}).status_code == 400
