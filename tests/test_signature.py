"""Page PDF, signature : l'image posée sur une page, celle tirée d'une photo, et celle gardée sur le PC."""
import base64
import io

import numpy as np
import pytest
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from test_page_pdf import _ajouter, _creer, _pdf, client  # noqa: F401

import conversion
import parametres
import web
from conversion import pdf


def _adresse(image):
    octets = io.BytesIO()
    image.save(octets, "PNG")
    return f"data:image/png;base64,{base64.b64encode(octets.getvalue()).decode()}"


def _signature(**change):
    """Deux carrés, rouge à gauche et bleu à droite, posés en haut à gauche d'une page."""
    im = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    im.paste((0, 0, 255, 255), (20, 0, 40, 20))
    return {"image": _adresse(im), "x": .1, "y": .1, "l": .4, "h": .2, "tour": 0, **change}


def _vue(octets, rang=0):
    """La page telle qu'un lecteur PDF la montre, et le rectangle (en parts) de ce qui y est rouge et bleu."""
    import pypdfium2
    doc = pypdfium2.PdfDocument(octets)
    im = doc[rang].render(scale=2).to_pil().convert("RGB")
    doc.close()
    a = np.asarray(im).astype(int)
    def boite(masque):
        ys, xs = np.nonzero(masque)
        return tuple(round(float(v), 2) for v in (xs.min() / im.width, ys.min() / im.height, (xs.max() + 1) / im.width, (ys.max() + 1) / im.height))
    return boite((a[..., 0] > 200) & (a[..., 1] < 60) & (a[..., 2] < 60)), boite((a[..., 2] > 200) & (a[..., 0] < 60) & (a[..., 1] < 60))


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("tour", [0, 90, 180, 270])
def test_signature_droite_et_a_sa_place(client, rotation, tour):   # noqa: F811
    """Quelle que soit la rotation écrite dans la page et celle faite dans la grille, elle se pose où on l'a vue, à l'endroit.
    La page est aussi rognée : son cadre visible ne commence pas à zéro."""
    ecrit = PdfWriter(clone_from=PdfReader(io.BytesIO(_pdf(["un"]))))
    ecrit.pages[0].cropbox = RectangleObject((30, 20, 280, 170))
    ecrit.pages[0].rotate(rotation)
    octets = io.BytesIO()
    ecrit.write(octets)
    recu = _ajouter(client, octets.getvalue()).json
    grande = Image.open(io.BytesIO(client.get(f"/api/pdf/vignette/{recu['id']}/0?grand=1&tour={tour}").data))
    assert (grande.width > grande.height) == ((rotation + tour) % 180 == 0)
    _, resultat = _creer(client, [(recu["id"], 0, tour, _signature(tour=tour))])
    rouge, bleu = _vue(resultat)
    assert rouge == pytest.approx((.1, .1, .3, .3), abs=.02) and bleu == pytest.approx((.3, .1, .5, .3), abs=.02)


def test_page_tournee_apres_la_signature(client):   # noqa: F811
    """La signature suit la page : posée en haut à gauche, un quart de tour à droite la met en haut à droite."""
    jid = _ajouter(client, _pdf(["un"])).json["id"]
    _, resultat = _creer(client, [(jid, 0, 90, _signature())])
    rouge, bleu = _vue(resultat)
    assert rouge == pytest.approx((.7, .1, .9, .3), abs=.02) and bleu == pytest.approx((.7, .3, .9, .5), abs=.02)


def test_seule_la_page_signee_change_et_son_texte_reste(client):   # noqa: F811
    jid = _ajouter(client, _pdf(["un", "deux"])).json["id"]
    pages = [(jid, 0, 0), (jid, 1, 0, _signature())]
    _, resultat = _creer(client, pages, mot_de_passe="abc")
    lu = PdfReader(io.BytesIO(resultat), password="abc")
    assert [p.extract_text().strip() for p in lu.pages] == ["un", "deux"] and [len(p.images) for p in lu.pages] == [0, 1]
    assert _creer(client, pages, separes=True)[0]["name"].endswith(".zip")


def test_signatures_refusees(client):   # noqa: F811
    jid = _ajouter(client, _pdf(["un"])).json["id"]
    grande, jpg = _adresse(Image.new("RGBA", (1401, 10))), io.BytesIO()
    Image.new("RGB", (9, 9)).save(jpg, "JPEG")
    faux = f"data:image/png;base64,{base64.b64encode(jpg.getvalue()).decode()}"
    for change in ({"x": .7}, {"y": .9}, {"l": 0}, {"h": -1}, {"x": "0"}, {"x": True}, {"l": float("nan")}, {"tour": 45}, {"tour": 0.0}, {"tour": []}, {"image": None},
                   {"image": "data:image/png;base64,!!"}, {"image": "data:image/png;base64,AAAA"}, {"image": "https://exemple.fr/a.png"}, {"image": grande}, {"image": faux}):
        r = client.post("/api/pdf/creer", json={"pages": [{"id": jid, "page": 0, "tour": 0, "signature": _signature(**change)}]})
        assert r.status_code == 400, change
    assert client.post("/api/pdf/creer", json={"pages": [{"id": jid, "page": 0, "tour": 0, "signature": "moi"}]}).status_code == 400


def _photo(fond=lambda x: 230 - x // 8):
    """Une feuille photographiée de travers dans la lumière : claire à gauche, dans l'ombre à droite, avec du grain."""
    ombre = np.tile([fond(x) for x in range(800)], (600, 1)) + np.random.default_rng(1).normal(0, 4, (600, 800))
    im = Image.fromarray(np.clip(ombre, 0, 255).astype(np.uint8)).convert("RGB")
    ImageDraw.Draw(im).line([(200, 300), (300, 200), (400, 400), (600, 280)], (20, 30, 90), 8)
    return im


def test_signature_tiree_d_une_photo(client):   # noqa: F811
    envoyer = lambda im, nom="s.png": client.post("/api/signature/photo", data={"file": (io.BytesIO(base64.b64decode(_adresse(im).split(",")[1])), nom)})   # noqa: E731
    im = pdf.lire_signature(envoyer(_photo()).json["image"])
    a = np.asarray(im)
    assert im.width == pytest.approx(408, abs=8) and im.height == pytest.approx(208, abs=8)   # rognée à l'encre
    assert .02 < (a[..., 3] > 200).mean() < .15 and (a[..., 3] < 10).mean() > .8              # le papier est parti, même dans l'ombre
    assert a[a[..., 3] > 200][:, 2].mean() > a[a[..., 3] > 200][:, 0].mean() + 30               # l'encre reste bleue
    transparente = Image.new("RGBA", (100, 80), (0, 0, 0, 0))
    transparente.paste((255, 255, 0, 255), (10, 20, 50, 40))
    assert pdf.lire_signature(envoyer(transparente).json["image"]).size == (40, 20)   # déjà détourée : même une encre claire reste
    for refusee in (envoyer(Image.new("RGB", (300, 200), "white")), client.post("/api/signature/photo", data={"file": (io.BytesIO(b"bonjour"), "a.txt")})):
        assert refusee.status_code == 422 and refusee.json["error"]
    assert client.post("/api/signature/photo").status_code == 400
    assert [p.name for p in web.TRAVAIL.iterdir() if p.is_dir() and any(p.iterdir())] == []   # la photo n'est pas gardée


def test_signature_gardee_puis_effacee(client, tmp_path, monkeypatch):   # noqa: F811
    monkeypatch.setattr(parametres, "FICHIER", tmp_path / "Fily" / "parametres.json")
    assert client.get("/api/signature").json == {"image": None}
    image = _signature()["image"]
    assert client.post("/api/signature", json={"image": image}).status_code == 204
    assert pdf.lire_signature(client.get("/api/signature").json["image"]).size == (40, 20)
    assert client.post("/api/signature", json={"image": "x"}).status_code == 400 == client.post("/api/signature", json=[1]).status_code
    assert client.delete("/api/signature").status_code == 204 == client.delete("/api/signature").status_code
    assert client.get("/api/signature").json == {"image": None} and list((tmp_path / "Fily").iterdir()) == []
    (tmp_path / "Fily" / "signature.png").write_bytes(b"abime")
    assert client.get("/api/signature").json == {"image": None}


def test_signature_illisible():
    with pytest.raises(conversion.ErreurConversion, match="dessinez"):
        pdf.lire_signature("data:image/png;base64,iVBORw0KGgo=")
