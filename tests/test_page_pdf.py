"""Page PDF : fichiers déposés, vignettes, puis pages assemblées dans un nouveau PDF."""
import io
import threading
import time
import zipfile

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, NumberObject
from reportlab.pdfgen import canvas

import web


def _pdf(textes, mot_de_passe=None, formulaire=False):
    """PDF de reportlab, une page par texte ; formulaire : un champ rempli et un lien vers la page suivante sur chacune."""
    octets = io.BytesIO()
    c = canvas.Canvas(octets, pagesize=(300, 200), pageCompression=0)
    for i, texte in enumerate(textes):
        c.drawString(20, 170, texte)
        if formulaire:
            c.acroForm.textfield(name=f"champ{i}", value=f"VALEUR-{texte}", x=20, y=100)
            c.bookmarkPage(f"p{i}")
            c.addOutlineEntry(f"Titre {texte}", f"p{i}")
            c.linkAbsolute("suite", f"p{(i + 1) % len(textes)}", (0, 0, 50, 50))
        c.showPage()
    c.save()
    if mot_de_passe:
        w = PdfWriter(clone_from=PdfReader(octets))
        w.encrypt(mot_de_passe, algorithm="AES-256")
        octets = io.BytesIO()
        w.write(octets)
    return octets.getvalue()


@pytest.fixture
def client(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _ajouter(client, contenu, nom="a.pdf", **champs):
    return client.post("/api/pdf/ajouter", data={"file": (io.BytesIO(contenu), nom), **champs})


def _creer(client, pages, **reste):
    """(tâche finie, octets du résultat) ; pages : (id, rang, rotation), avec une signature au besoin."""
    r = client.post("/api/pdf/creer", json={"pages": [{"id": i, "page": p, "tour": t, "signature": s[0] if s else None} for i, p, t, *s in pages], "nom": "tout", **reste})
    assert r.status_code == 200, r.json
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{r.json['id']}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done", tache
    return tache, client.get(f"/api/download/{r.json['id']}").data


def _textes(octets, **options):
    return [p.extract_text().split("\n")[0] for p in PdfReader(io.BytesIO(octets), **options).pages]


def test_fusionner_trier_et_tourner(client):
    a, b = (_ajouter(client, _pdf(t)).json for t in (["A1", "A2", "A3"], ["B1", "B2"]))
    assert [round(c) for c in a["pages"][0]] == [300, 200] and len(a["pages"]) == 3 and not a["signe"]
    tache, octets = _creer(client, [(b["id"], 1, 0), (a["id"], 2, 90), (a["id"], 0, 0), (b["id"], 0, 270)])
    assert tache["name"] == "tout.pdf" and "reglages" not in tache and tache["size"] == len(octets)
    assert _textes(octets) == ["B2", "A3", "A1", "B1"]
    assert [p.rotation for p in PdfReader(io.BytesIO(octets)).pages] == [0, 90, 0, 270]
    assert not list(web.TRAVAIL.glob("*/sources"))


def test_rien_ne_reste_des_pages_retirees(client):
    """Un lien ou un champ de formulaire peut désigner une page retirée : son texte ne doit pas rester caché dans le fichier."""
    a = _ajouter(client, _pdf(["GARDE", "SECRET", "AUSSI"], formulaire=True)).json
    octets = _creer(client, [(a["id"], 2, 0), (a["id"], 0, 0)])[1]
    clair = io.BytesIO()
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(octets)))
    w.write(clair)
    assert b"SECRET" not in octets and b"SECRET" not in clair.getvalue()
    assert set(PdfReader(io.BytesIO(octets)).get_fields()) == {"champ0", "champ2"}


def test_un_pdf_par_page(client):
    a = _ajouter(client, _pdf(["A1", "A2"])).json["id"]
    tache, octets = _creer(client, [(a, 1, 0), (a, 0, 90)], separes=True)
    assert tache["name"] == "tout.zip"
    with zipfile.ZipFile(io.BytesIO(octets)) as z:
        assert [_textes(z.read(n)) for n in ("page-001.pdf", "page-002.pdf")] == [["A2"], ["A1"]]
    assert _creer(client, [(a, 1, 0)], separes=True)[0]["name"] == "tout.pdf"


def test_mot_de_passe(client):
    contenu = _pdf(["A1"], "été")
    for champs, message in ({}, "protégé"), ({"mot_de_passe": "faux"}, "incorrect"):
        r = _ajouter(client, contenu, **champs)
        assert r.status_code == 422 and r.json["protege"] and message in r.json["error"]
    a = _ajouter(client, contenu, mot_de_passe="été").json["id"]
    assert client.get(f"/api/pdf/vignette/{a}/0").status_code == 200
    assert _textes(_creer(client, [(a, 0, 0)])[1]) == ["A1"]   # recréé sans protection
    octets = _creer(client, [(a, 0, 0)], mot_de_passe="clé")[1]
    assert PdfReader(io.BytesIO(octets)).is_encrypted and _textes(octets, password="clé") == ["A1"]


def test_images_et_refus(client):
    photo = io.BytesIO()
    Image.new("RGB", (4000, 3000), "red").save(photo, "JPEG")
    a = _ajouter(client, photo.getvalue(), "p.jpg").json
    assert [round(c) for c in a["pages"][0]] == [842, 632]   # pas une page d'un mètre et demi
    octets = _creer(client, [(a["id"], 0, 0)])[1]
    lu = PdfReader(io.BytesIO(octets)).pages[0]
    assert round(lu.mediabox.width) == 842 and lu.images[0].image.size == (4000, 3000)
    r = _ajouter(client, b"bonjour", "note.txt")
    assert r.status_code == 422 and "PDF ou une image" in r.json["error"] and not r.json["protege"]
    assert _ajouter(client, b"%PDF-1.4 rien", "casse.pdf").status_code == 422
    assert len(web.TACHES) == 2 and len([d for d in web.TRAVAIL.iterdir() if d.is_dir()]) == 2


def test_signe(client):
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(_pdf(["A1"]))))
    w.root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/SigFlags"): NumberObject(3)})
    octets = io.BytesIO()
    w.write(octets)
    assert _ajouter(client, octets.getvalue()).json["signe"]


@pytest.mark.parametrize("change, code", [({"page": 1}, 400), ({"page": -1}, 400), ({"page": True}, 400), ({"tour": 45}, 400),
                                          ({"tour": None}, 400), ({"id": "x"}, 409), ({"id": []}, 409)])
def test_demandes_refusees(client, change, code):
    a = _ajouter(client, _pdf(["A1"])).json["id"]
    assert client.post("/api/pdf/creer", json={"pages": [{"id": a, "page": 0, "tour": 0, **change}]}).status_code == code
    for corps in ({"pages": []}, {"pages": 3}, [], {"pages": [3]}, {"pages": [], "nom": 3}):
        assert client.post("/api/pdf/creer", json=corps).status_code in (400, 409)


def test_nom_nettoye_et_vignette_absente(client):
    a = _ajouter(client, _pdf(["A1"])).json["id"]
    assert _creer(client, [(a, 0, 0)], nom='../été : "v1.2"')[0]["name"] == "été  v1.2.pdf"
    assert _creer(client, [(a, 0, 0)], nom=" ")[0]["name"] == "document.pdf"
    assert client.get(f"/api/pdf/vignette/{a}/1").status_code == 404


def test_vignettes_en_parallele(client):
    """pdfium ne supporte pas deux appels à la fois : sans verrou, Fily entier se fermait."""
    a = _ajouter(client, _pdf([f"P{i}" for i in range(40)])).json["id"]
    app, codes = client.application, []
    fils = [threading.Thread(target=lambda d=d: codes.extend(app.test_client().get(f"/api/pdf/vignette/{a}/{i}").status_code
                                                            for i in range(d, 40, 8))) for d in range(8)]
    [f.start() for f in fils]
    [f.join() for f in fils]
    assert codes == [200] * 40
