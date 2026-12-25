"""Infos cachées d'une photo ou d'un PDF : lues, puis retirées sans toucher à l'image."""
import io
import json
import time

import pillow_heif
import pytest
from PIL import Image, ImageChops, PngImagePlugin

import conversion
import web
from conversion import infos

TOUT = {"lieu", "auteur", "appareil", "date", "logiciel", "titre"}
SECRETS = [b"Camille", b"NUMERO-77", b"Pixel 8", b"Snapseed", b"2026:08:14", b"Chez moi", b"Nancy"]
XMP = (b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
       b'<rdf:Description xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/" photoshop:City="Nancy">'
       b"<dc:creator><rdf:Seq><rdf:li>Camille Martin</rdf:li></rdf:Seq></dc:creator></rdf:Description></rdf:RDF></x:xmpmeta>")


def _exif(sens=6):
    exif = Image.Exif()
    exif[0x010F], exif[0x0110], exif[0x0131], exif[0x013B] = "Google", "Pixel 8", "Snapseed 2.21", "Camille Élodie Martin".encode()
    exif[0x010E], exif[0x0132], exif[0x0112] = "Chez moi", "2026:08:14 16:42:00", sens
    exif[0x8769] = {0x9003: "2026:08:14 16:42:00", 0xA431: "NUMERO-77", 0x927C: b"fabricant NUMERO-77 " * 5, 0x8827: 100}
    exif[0x8825] = {1: "N", 2: (48.0, 41.0, 31.56), 3: "W", 4: (6.0, 11.0, 3.84)}
    return exif


def _image():
    return Image.effect_noise((160, 120), 60).convert("RGB")


def _photo(dossier, ext, sens=6, **options):
    chemin = dossier / f"photo.{ext}"
    im = _image()
    if ext == "heic":
        pillow_heif.register_heif_opener()
        im.save(chemin, "HEIF", exif=_exif(sens).tobytes(), xmp=XMP)
    elif ext == "png":
        textes = PngImagePlugin.PngInfo()
        textes.add_text("Author", "Camille Martin")
        textes.add_itxt("XML:com.adobe.xmp", XMP.decode())
        textes.add_text("parameters", "Chez moi, un chat")
        im.save(chemin, exif=_exif(sens), pnginfo=textes, dpi=(300, 300))
    else:
        im.save(chemin, exif=_exif(sens), xmp=XMP, **options)
    return chemin


def _lire(chemin):
    return {i["cle"]: i["valeur"] for i in infos.lire_infos(chemin)[0]}


def _retirer(chemin, garder=()):
    dossier = chemin.parent / "sortie"
    dossier.mkdir(exist_ok=True)
    return infos.retirer_infos(chemin, dossier, lambda p: None, list(garder))


def _pixels(chemin):
    with Image.open(chemin) as im:
        return im.convert("RGB")


@pytest.mark.parametrize("ext", ["jpg", "png", "webp", "heic", "avif"])
def test_photo_tout_retirer(tmp_path, ext):
    source = _photo(tmp_path, ext)
    lu = _lire(source)
    assert set(lu) == TOUT, lu
    assert lu["lieu"].startswith("48.69210, -6.18440") and ("Camille" if ext == "avif" else "Camille Élodie Martin") in lu["auteur"]
    assert lu["appareil"].startswith("Google, Pixel 8") and "NUMERO-77" in lu["appareil"] and "fabricant" in lu["appareil"]
    copie = _retirer(source)
    octets = copie.read_bytes()
    assert _lire(copie) == {} and not [s for s in SECRETS if s in octets]
    assert ImageChops.difference(_pixels(source), _pixels(copie)).getbbox() is None   # pas recompressée
    if ext in ("jpg", "png", "webp"):   # HEIC et AVIF écrivent leur sens ailleurs
        assert Image.open(copie).getexif()[0x0112] == 6


@pytest.mark.parametrize("ext", ["jpg", "png", "webp", "heic", "avif"])
def test_photo_garder_une_partie(tmp_path, ext):
    source = _photo(tmp_path, ext)
    copie = _retirer(source, ["auteur", "date"])
    lu, octets = _lire(copie), copie.read_bytes()
    assert set(lu) == {"auteur", "date"} and ("Camille" if ext == "avif" else "Camille Élodie Martin") in lu["auteur"] and lu["date"] == "2026-08-14 16:42"
    assert not [s for s in (b"NUMERO-77", b"Pixel", b"Snapseed", b"Chez moi", b"Nancy") if s in octets]


def test_info_du_seul_xmp_gardee(tmp_path):
    source = tmp_path / "photo.jpg"
    _image().save(source, xmp=XMP)
    assert _lire(source) == {"lieu": "Nancy", "auteur": "Camille Martin"}
    assert _lire(_retirer(source, ["auteur"])) == {"auteur": "Camille Martin"}


def test_jpeg_profil_garde_et_suite_retiree(tmp_path):
    from PIL import ImageCms
    profil = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    source = _photo(tmp_path, "jpg", icc_profile=profil, progressive=True, comment=b"Chez moi")
    source.write_bytes(source.read_bytes() + b"ftypmp42 video cachee Nancy" * 200)   # photo animée
    assert "cachée à la suite" in infos.lire_infos(source)[1]
    copie = _retirer(source)
    assert b"Nancy" not in copie.read_bytes() and Image.open(copie).info["icc_profile"] == profil
    assert ImageChops.difference(_pixels(source), _pixels(copie)).getbbox() is None


def test_jpeg_cmjn_garde_ses_couleurs(tmp_path):
    source = tmp_path / "photo.jpg"
    _image().convert("CMYK").save(source, exif=_exif())
    assert ImageChops.difference(_pixels(source), _pixels(_retirer(source))).getbbox() is None


def test_png_anime_garde_ses_images(tmp_path):
    source = tmp_path / "anime.png"
    images = [Image.new("RGB", (20, 20), c) for c in ("red", "blue", "green")]
    images[0].save(source, save_all=True, append_images=images[1:], exif=_exif())
    assert Image.open(_retirer(source)).n_frames == 3


def _pdf(chemin):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject
    photo = io.BytesIO()
    _image().save(photo, "JPEG", exif=_exif(1))
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    brut = io.BytesIO()
    c = canvas.Canvas(brut)
    c.drawString(50, 700, "Bonjour")
    c.drawImage(ImageReader(photo), 50, 400)
    c.save()
    w = PdfWriter(clone_from=io.BytesIO(brut.getvalue()))
    w.metadata = {"/Author": "Camille Martin", "/Creator": "Snapseed", "/Title": "Chez moi", "/CreationDate": "D:20260814164200+02'00'", "/Societe": "Nancy"}
    xmp = DecodedStreamObject()
    xmp.set_data(XMP)
    w._root_object[NameObject("/Metadata")] = w._add_object(xmp)
    for objet in w._objects:   # la photo telle que l'appareil l'a écrite, avec son Exif
        if hasattr(objet, "get") and objet.get("/Subtype") == "/Image":
            objet._data = photo.getvalue()
            objet[NameObject("/Filter")] = NameObject("/DCTDecode")
    w.write(chemin)
    return chemin


def test_pdf(tmp_path):
    source = _pdf(tmp_path / "rapport.pdf")
    lu = _lire(source)
    assert lu["auteur"] == "Camille Martin" and lu["date"] == "2026-08-14 16:42" and lu["lieu"] == "Nancy" and "Chez moi" in lu["titre"]
    assert b"NUMERO-77" in source.read_bytes()
    copie = _retirer(source)
    assert _lire(copie) == {} and not [s for s in [*SECRETS, b"pypdf"] if s in copie.read_bytes()]
    from pypdf import PdfReader
    page = PdfReader(copie).pages[0]
    assert "Bonjour" in page.extract_text() and page.images[0].image.size == (160, 120)
    assert _lire(_retirer(source, ["auteur"])) == {"auteur": "Camille Martin"}


def test_pdf_modifie_ne_garde_pas_ses_anciennes_infos(tmp_path):
    from pypdf import PdfWriter
    source = _pdf(tmp_path / "rapport.pdf")
    avec = tmp_path / "suite.pdf"
    w = PdfWriter(str(source), incremental=True)
    w.metadata = {"/Author": "Autre"}
    w.write(avec)
    assert b"Camille" in avec.read_bytes()
    assert not [s for s in SECRETS if s in _retirer(avec).read_bytes()]


def test_pdf_auteur_des_commentaires(tmp_path):
    """Le nom et la date d'un commentaire partent, son texte reste ; un champ de formulaire garde son nom."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject
    w = PdfWriter()
    page = w.add_blank_page(300, 300)
    note = DictionaryObject({NameObject("/Subtype"): NameObject("/Text"), NameObject("/Contents"): TextStringObject("à revoir"),
                             NameObject("/T"): TextStringObject("Camille Martin"), NameObject("/M"): TextStringObject("D:20260814164200")})
    champ = DictionaryObject({NameObject("/Subtype"): NameObject("/Widget"), NameObject("/T"): TextStringObject("ville")})
    page[NameObject("/Annots")] = ArrayObject([note, w._add_object(champ)])
    source = tmp_path / "note.pdf"
    w.write(source)
    assert _lire(source)["auteur"] == "Camille Martin" and _lire(source)["date"] == "2026-08-14 16:42"
    copie = _retirer(source, ["date"])
    assert _lire(copie) == {"date": "2026-08-14 16:42"}
    note, champ = (a.get_object() for a in PdfReader(copie).pages[0]["/Annots"])
    assert "/T" not in note and note["/Contents"] == "à revoir" and champ["/T"] == "ville"


def test_fichier_abime(tmp_path):
    source = tmp_path / "photo.jpg"
    source.write_bytes(_photo(tmp_path, "jpg").read_bytes()[:900] + b"\0" * 50)
    with pytest.raises(conversion.ErreurConversion):
        _retirer(source)


@pytest.fixture
def client():
    with web.creer_app().test_client() as c:
        yield c


def test_routes(client, tmp_path):
    source = _photo(tmp_path, "jpg")
    envoi = lambda octets, nom: client.post("/api/infos/ajouter", data={"file": (io.BytesIO(octets), nom)})   # noqa: E731
    recu = envoi(source.read_bytes(), "vacances.jpg").get_json()
    assert {i["cle"] for i in recu["infos"]} == TOUT and recu["remarque"] == ""
    r = client.post("/api/infos/retirer", json={"id": recu["id"], "garder": ["date"]}).get_json()
    for _ in range(100):
        t = client.get(f"/api/job/{r['id']}").get_json()
        if t["status"] != "working":
            break
        time.sleep(0.05)
    assert t["status"] == "done" and t["name"] == "vacances-sans-infos.jpg", t
    assert "Camille" not in json.dumps(client.get("/api/jobs").get_json())
    assert client.post("/api/infos/retirer", json={"id": recu["id"], "garder": ["mot"]}).status_code == 400
    assert client.post("/api/infos/retirer", json={"id": r["id"], "garder": []}).status_code == 409
    assert envoi(b"a;b\n1;2\n", "table.csv").status_code == 422
