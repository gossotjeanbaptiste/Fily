"""Page Retoucher : tourner, retourner, cacher des zones, recadrer et redimensionner une image."""
import io
import time

import pytest
from PIL import Image

import web
from conversion import retouche

ENTIER = {"tours": 0, "miroir": False, "cadre": [0, 0, 60, 40], "zones": [], "flou": False, "largeur": 60, "format": "png"}


@pytest.fixture
def client(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _quatre_coins():
    """60 × 40 : rouge en haut à gauche, vert en haut à droite, bleu en bas à gauche, jaune en bas à droite."""
    im = Image.new("RGB", (60, 40), "red")
    im.paste("lime", (30, 0, 60, 20))
    im.paste("blue", (0, 20, 30, 40))
    im.paste("yellow", (30, 20, 60, 40))
    return im


def _octets(im, format="PNG", **options):
    f = io.BytesIO()
    im.save(f, format, **options)
    return f.getvalue()


def _ajouter(client, contenu, nom="a.png"):
    return client.post("/api/retoucher/ajouter", data={"file": (io.BytesIO(contenu), nom)})


def _creer(client, contenu, nom="a.png", **change):
    jid = _ajouter(client, contenu, nom).json["id"]
    r = client.post("/api/retoucher/creer", json={"id": jid, **ENTIER, **change})
    assert r.status_code == 200, r.json
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{r.json['id']}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done", tache
    return tache["name"], client.get(f"/api/download/{r.json['id']}").data


def _coins(im):
    noms = {(255, 0, 0): "R", (0, 255, 0): "V", (0, 0, 255): "B", (255, 255, 0): "J", (0, 0, 0): "N"}
    l, h = im.size
    return "".join(noms[im.convert("RGB").getpixel(p)] for p in ((2, 2), (l - 3, 2), (2, h - 3), (l - 3, h - 3)))


@pytest.mark.parametrize("tours, miroir, attendu", [
    (0, False, "RVBJ"), (1, False, "BRJV"), (2, False, "JBVR"), (3, False, "VJRB"),
    (0, True, "VRJB"), (1, True, "JVBR"), (3, True, "RBVJ")])   # miroir d'abord, puis la rotation : l'ordre inverse donnerait autre chose
def test_sens(tours, miroir, attendu):
    im = _quatre_coins()
    cadre = (0, 0, *(im.size[::-1] if tours % 2 else im.size))
    sortie = retouche._appliquer(im.convert("RGBA"), tours, miroir, cadre, [], False, cadre[2])
    assert _coins(sortie) == attendu and sortie.size == cadre[2:]


def test_zone_et_cadre_se_lisent_sur_l_image_tournee(client):
    """Après un quart de tour à droite, le bleu est en haut à gauche : la zone qui l'y couvre le cache, lui et pas le rouge."""
    nom, octets = _creer(client, _octets(_quatre_coins()), tours=1, cadre=[0, 0, 40, 60], zones=[[0, 0, 20, 30]], largeur=40)
    im = Image.open(io.BytesIO(octets))
    assert nom == "a-retouche.png" and im.size == (40, 60) and _coins(im) == "NRJV"
    _, octets = _creer(client, _octets(_quatre_coins()), tours=1, cadre=[20, 0, 20, 30], largeur=20)
    assert _coins(Image.open(io.BytesIO(octets))) == "RRRR"


def test_largeur_garde_les_proportions(client):
    _, octets = _creer(client, _octets(_quatre_coins()), cadre=[30, 0, 30, 40], largeur=90)
    im = Image.open(io.BytesIO(octets))
    assert im.size == (90, 120) and _coins(im) == "VVJJ"


def test_noir_opaque_meme_sur_du_transparent(client):
    _, octets = _creer(client, _octets(Image.new("RGBA", (60, 40), (9, 9, 9, 0))), zones=[[10, 10, 20, 10]])
    im = Image.open(io.BytesIO(octets))
    assert im.getpixel((15, 15)) == (0, 0, 0, 255) and im.getpixel((5, 5))[3] == 0


def test_flou_perd_les_details_et_ne_deborde_pas(client):
    im = Image.new("L", (60, 40))
    im.putdata([255 * (x % 2) for _ in range(40) for x in range(60)])   # rayures d'un pixel
    _, octets = _creer(client, _octets(im), zones=[[10, 10, 30, 20]], flou=True)
    sortie = Image.open(io.BytesIO(octets)).convert("L")
    bas, haut = sortie.crop((10, 10, 40, 30)).getextrema()
    assert haut - bas < 12 and sortie.crop((0, 0, 60, 10)).getextrema() == (0, 255) and sortie.getpixel((41, 15)) == 255


def test_jpg_garde_la_date_mais_ni_la_position_ni_la_miniature(client):
    """La petite image rangée dans une photo montrerait ce qu'on vient de cacher."""
    mini = _octets(Image.new("RGB", (16, 16), "red"), "JPEG")
    exif = Image.Exif()
    exif[0x0132] = "2026:01:02 03:04:05"
    exif[0x8825] = {1: "N", 2: (48.0, 51.0, 0.0)}
    photo = _octets(_quatre_coins(), "JPEG", exif=exif.tobytes() + mini)
    assert mini in photo
    nom, octets = _creer(client, photo, "a.jpg", zones=[[0, 0, 30, 20]], format="jpg")
    garde = Image.open(io.BytesIO(octets)).getexif()
    assert nom == "a-retouche.jpg" and garde[0x0132] == "2026:01:02 03:04:05" and not garde.get_ifd(0x8825) and mini not in octets


def test_photo_couchee_est_redressee_avant_tout(client):
    exif = Image.Exif()
    exif[0x0112] = 6   # à tourner d'un quart de tour à droite
    photo = _octets(_quatre_coins(), "JPEG", exif=exif, quality=100)
    recu = _ajouter(client, photo, "a.jpg").json
    assert (recu["largeur"], recu["hauteur"], recu["format"]) == (40, 60, "jpg")
    vue = Image.open(io.BytesIO(client.get(f"/api/retoucher/vue/{recu['id']}").data)).convert("RGB")
    assert vue.size == (40, 60) and vue.getpixel((3, 3))[2] > 200   # le bleu, en haut à gauche


@pytest.mark.parametrize("im, format, nom, attendu", [
    (Image.new("RGB", (9, 9)), "BMP", "a.bmp", "jpg"), (Image.new("RGBA", (9, 9)), "TIFF", "a.tif", "png"), (Image.new("RGB", (9, 9)), "WEBP", "a.webp", "webp")])
def test_format_conseille(client, im, format, nom, attendu):
    assert _ajouter(client, _octets(im, format), nom).json["format"] == attendu


@pytest.mark.parametrize("contenu, nom, message", [
    (b"a;b\n1;2\n", "a.csv", "image"), (b"\x89PNG\r\n\x1a\n" + b"x" * 50, "a.png", "illisible"),
    (_octets(Image.new("RGB", (9, 9)), "GIF", save_all=True, append_images=[Image.new("RGB", (9, 9), "red")]), "a.gif", "image fixe")], ids=["tableau", "abimée", "animée"])
def test_fichiers_refuses(client, contenu, nom, message):
    r = _ajouter(client, contenu, nom)
    assert r.status_code == 422 and message in r.json["error"]
    assert not web.TACHES and [d for d in web.TRAVAIL.iterdir() if d.is_dir()] == []
    assert client.post("/api/retoucher/ajouter").status_code == 400


@pytest.mark.parametrize("change", [
    {"tours": 4}, {"tours": True}, {"miroir": 1}, {"flou": None}, {"format": "exe"}, {"format": []}, {"zones": None}, {"zones": [[0, 0, 61, 1]]}, {"zones": [[0, 0, 5]]},
    {"cadre": None}, {"cadre": [0, 0, 0, 5]}, {"cadre": [-1, 0, 5, 5]}, {"cadre": [0.0, 0, 5, 5]}, {"cadre": [0, 1, 60, 40]}, {"tours": 1},
    {"largeur": 0}, {"largeur": 60.5}, {"largeur": 10 ** 6}])
def test_demandes_refusees(client, change):
    jid = _ajouter(client, _octets(_quatre_coins())).json["id"]
    assert client.post("/api/retoucher/creer", json={"id": jid, **ENTIER, **change}).status_code == 400


def test_fichier_retire(client):
    jid = _ajouter(client, _octets(_quatre_coins())).json["id"]
    assert client.delete(f"/api/job/{jid}").status_code == 204
    assert client.post("/api/retoucher/creer", json={"id": jid, **ENTIER}).status_code == 409 and client.post("/api/retoucher/creer", json=[]).status_code == 409
    assert client.get(f"/api/retoucher/vue/{jid}").status_code == 404


def test_trop_grande_pour_le_webp(tmp_path):
    source = tmp_path / "a.png"
    Image.new("RGB", (17000, 2)).save(source)
    import conversion
    with pytest.raises(conversion.ErreurConversion, match="PNG"):
        retouche.retoucher(source, tmp_path, lambda p: None, "webp", tours=0, miroir=False, cadre=[0, 0, 17000, 2], zones=[], flou=False, largeur=17000)
