"""Page Alléger : vidéos, sons, PDF, documents Office et STL (les images sont dans test_alleger.py)."""
import io
import json
import subprocess
import time
import zipfile

import docx
import numpy
import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter

import conversion
import web
from conversion import allegement, media

FF = media.ffmpeg_exe()
TOUS = [f for fs in allegement.ACCEPTES.values() for f in fs]


def _ff(*args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def _photo(cote=1400, mode="RGB"):
    grain = numpy.random.default_rng(1).integers(0, 60, (cote, cote, 3)) + numpy.linspace(0, 190, cote)[None, :, None]
    return Image.fromarray(grain.astype("uint8")).convert(mode)


def _video(chemin, *options, duree=4):
    _ff("-f", "lavfi", "-i", f"testsrc2=s=640x360:r=25:d={duree}", "-f", "lavfi", "-i", f"sine=d={duree}", "-vf", "noise=alls=20:allf=t", "-pix_fmt", "yuv420p", *options, chemin)
    return chemin


def _alleger(source, tmp_path, poids, acceptes=TOUS, **reste):
    dossier = tmp_path / "sortie"
    dossier.mkdir(exist_ok=True)
    sortie, bilan = allegement.alleger(source, dossier, lambda p: None, poids, acceptes, **reste)
    assert sortie.stat().st_size <= poids
    return sortie, bilan


@pytest.mark.parametrize("cible", allegement.ACCEPTES["video"])
def test_video_tient_dans_le_poids(tmp_path, cible):
    source = _video(tmp_path / "v.avi", "-c:v", "mpeg4", "-q:v", "2")
    sortie, bilan = _alleger(source, tmp_path, 250_000, [cible])
    assert sortie.suffix == f".{cible}" and sortie.stat().st_size > 120_000 and not bilan["intacte"]
    entete = media._entete(FF, sortie)
    assert {p["genre"] for p in media.pistes(FF, sortie, entete)} == {"video", "audio"}
    assert abs(media.duree(FF, sortie, entete) - 4) < 0.3
    assert (tmp_path / "sortie" / "apres.apercu").exists() and not list(tmp_path.glob("passe*"))


def test_video_dimensions(tmp_path):
    source = _video(tmp_path / "v.mp4")
    assert _alleger(source, tmp_path, 10_000_000)[0] == source
    assert max(_alleger(source, tmp_path, 10_000_000, cote=320)[1]["apres"]) == 320
    assert max(_alleger(source, tmp_path, 60_000)[1]["apres"]) < 640
    with pytest.raises(conversion.ErreurConversion, match="Autorisez"):
        _alleger(source, tmp_path, 25_000, reduire=False)
    with pytest.raises(conversion.ErreurConversion, match="Impossible"):
        _alleger(source, tmp_path, 3_000)


def test_video_debout_reste_debout(tmp_path):
    """Un téléphone enregistre couché, avec une note qui dit de tourner."""
    couchee = _video(tmp_path / "c.mp4")
    _ff("-display_rotation", "90", "-i", couchee, "-c", "copy", tmp_path / "v.mp4")
    bilan = _alleger(tmp_path / "v.mp4", tmp_path, 200_000, cote=320)[1]
    assert bilan["avant"] == (360, 640) and bilan["apres"] == (180, 320)


def test_video_qui_change_seulement_de_format(tmp_path):
    source = _video(tmp_path / "v.mkv", "-c:v", "libx264")
    sortie, bilan = _alleger(source, tmp_path, 10_000_000, ["mp4"])
    assert bilan["debit"] is None and sortie.suffix == ".mp4"   # image copiée, pas réencodée


def test_video_sans_duree(tmp_path):
    """Enregistrée par un navigateur : la durée manque dans l'en-tête, sans elle le débit ne se calcule pas."""
    vraie = _video(tmp_path / "v.webm", "-c:v", "libvpx", "-b:v", "2M", "-c:a", "libopus")
    with open(tmp_path / "sans.webm", "wb") as f:
        subprocess.run([FF, "-loglevel", "error", "-i", str(vraie), "-c", "copy", "-f", "webm", "-live", "1", "-"], stdout=f, check=True)
    assert media.duree(FF, tmp_path / "sans.webm") is None
    _alleger(tmp_path / "sans.webm", tmp_path, 200_000)


@pytest.mark.parametrize("nom", ["Passeport.mp4", "passe-0.log.mp4"])
def test_video_nommee_comme_les_mesures_de_ffmpeg(tmp_path, nom):
    source = _video(tmp_path / nom)
    _alleger(source, tmp_path, 200_000)
    assert source.exists() and not list(tmp_path.glob("passe-0.log")) and not list(tmp_path.glob("*.mbtree"))
    allegement.alleger(source, tmp_path, lambda p: None, 200_000, TOUS)   # comme dans Fily : résultat à côté de la source
    assert (tmp_path / f"{source.stem}-allege.mp4").exists()


def test_image_plus_courte_que_le_son(tmp_path):
    _ff("-f", "lavfi", "-i", "testsrc2=s=640x360:d=2", "-f", "lavfi", "-i", "anoisesrc=d=20:a=0.2", "-pix_fmt", "yuv420p", tmp_path / "v.mp4")
    assert _alleger(tmp_path / "v.mp4", tmp_path, 10_000_000)[1]["intacte"]
    assert not _alleger(tmp_path / "v.mp4", tmp_path, 150_000)[1]["intacte"]


def test_mp4_sans_image(tmp_path):
    source = tmp_path / "voix.mp4"
    _ff("-f", "lavfi", "-i", "anoisesrc=d=10", source)
    assert _alleger(source, tmp_path, 10_000_000, ["mp4", "mp3"])[0] == source
    assert _alleger(source, tmp_path, 70_000, ["mp4", "ogg"])[0].suffix == ".ogg"
    with pytest.raises(conversion.ErreurConversion, match="que du son"):
        _alleger(source, tmp_path, 50_000, ["mp4"])


def test_debit_affiche_est_le_vrai(tmp_path):
    _ff("-f", "lavfi", "-i", "anoisesrc=d=20:r=8000", tmp_path / "s.wav")
    sortie, bilan = _alleger(tmp_path / "s.wav", tmp_path, 250_000, ["m4a"])
    assert bilan["debit"] == round(sortie.stat().st_size * 8 / 20 / 1000) < 60


@pytest.mark.parametrize("cible", allegement.ACCEPTES["audio"])
def test_son_tient_dans_le_poids(tmp_path, cible):
    _ff("-f", "lavfi", "-i", "anoisesrc=d=10:a=0.3", "-ac", 2, tmp_path / "s.wav")
    for poids in 150_000, 50_000:
        sortie, bilan = _alleger(tmp_path / "s.wav", tmp_path, poids, [cible])
        assert sortie.stat().st_size > poids * 0.5 and abs(media.duree(FF, sortie) - 10) < 0.2 and bilan["genre"] == "son"
    with pytest.raises(conversion.ErreurConversion, match="Impossible"):
        _alleger(tmp_path / "s.wav", tmp_path, 10_000, [cible])


def test_pochette_retiree_si_elle_ne_tient_pas(tmp_path):
    _photo(500).save(tmp_path / "p.png")
    _ff("-f", "lavfi", "-i", "anoisesrc=d=10:a=0.3", "-i", tmp_path / "p.png", "-map", 0, "-map", 1, "-c:v", "copy", "-disposition:v", "attached_pic",
        "-b:a", "320k", tmp_path / "s.mp3")
    assert _alleger(tmp_path / "s.mp3", tmp_path, 250_000)[1]["pochette_retiree"]


def test_pdf_images_allegees_texte_intact(tmp_path):
    from reportlab.pdfgen import canvas
    _photo().save(tmp_path / "p.jpg", quality=95)
    logo = _photo(600)
    logo.putalpha(Image.linear_gradient("L").resize(logo.size))
    logo.save(tmp_path / "l.png")
    c = canvas.Canvas(str(tmp_path / "d.pdf"))
    for i in range(2):
        c.drawString(50, 800, f"Bonjour page {i}")
        c.drawImage(str(tmp_path / "p.jpg"), 50, 300, 400, 400)
        c.drawImage(str(tmp_path / "l.png"), 50, 50, 200, 200, mask="auto")
        c.showPage()
    c.save()
    poids = (tmp_path / "d.pdf").stat().st_size
    sortie, bilan = _alleger(tmp_path / "d.pdf", tmp_path, poids // 4, ["jpg"])   # reste un PDF, quels que soient les formats cochés
    lu = PdfReader(sortie)
    assert bilan["images"] == 2 and [p.extract_text().strip() for p in lu.pages] == ["Bonjour page 0", "Bonjour page 1"]
    # les couleurs et la transparence tiennent : même page, à peu de chose près
    import pypdfium2
    vues = []
    for f in tmp_path / "d.pdf", sortie:
        with pypdfium2.PdfDocument(str(f)) as doc:
            vues.append(numpy.asarray(doc[0].render(scale=0.3).to_pil().convert("RGB"), int))
    assert abs(vues[0] - vues[1]).mean() < 3
    taille = lambda f: max(x["/Width"] for x in (r.get_object() for r in PdfReader(f).pages[0]["/Resources"]["/XObject"].values()))
    assert taille(_alleger(tmp_path / "d.pdf", tmp_path, poids // 4, reduire=False)[0]) == 1400
    with pytest.raises(conversion.ErreurConversion, match="Impossible"):
        _alleger(tmp_path / "d.pdf", tmp_path, 2_000)


def test_pdf_transparence_allegee(tmp_path):
    """Le masque porte « /Decode [0 1] », la valeur normale : il s'allège comme une image."""
    from reportlab.pdfgen import canvas
    im = _photo(1000)
    im.putalpha(Image.effect_noise(im.size, 80))
    im.save(tmp_path / "l.png")
    c = canvas.Canvas(str(tmp_path / "d.pdf"))
    c.drawImage(str(tmp_path / "l.png"), 0, 0, 400, 400, mask="auto")
    c.save()
    assert _alleger(tmp_path / "d.pdf", tmp_path, 400_000)[1]["images"] == 2


def test_pdf_d_imprimerie_message_juste(tmp_path):
    _photo(600, "CMYK").save(tmp_path / "d.pdf", quality=95)
    with pytest.raises(conversion.ErreurConversion, match="imprimerie"):
        _alleger(tmp_path / "d.pdf", tmp_path, 20_000)


def test_croix_arrete_les_images_d_un_document():
    faits = []

    def retiree(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        allegement._en_parallele(lambda n: (time.sleep(0.01), faits.append(n)), range(500), retiree)
    assert len(faits) < 50


def test_document_pas_plus_abime_que_necessaire(tmp_path):
    Image.effect_noise((1600, 1200), 60).convert("RGB").save(tmp_path / "d.pdf", quality=95)
    poids = (tmp_path / "d.pdf").stat().st_size
    for part in 0.6, 0.3, 0.1:
        assert _alleger(tmp_path / "d.pdf", tmp_path, int(poids * part))[0].stat().st_size > poids * part * 0.6


def test_pdf_protege_ou_signe_refuse(tmp_path):
    _photo(300).save(tmp_path / "d.pdf")
    for nom, faire in ("protege", lambda w: w.encrypt("", "maitre", algorithm="RC4-128")), ("signe", None):
        w = PdfWriter(clone_from=tmp_path / "d.pdf")
        if faire:
            faire(w)
        else:
            from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject
            w.root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/SigFlags"): NumberObject(3), NameObject("/Fields"): ArrayObject()})
        w.write(tmp_path / "x.pdf")
        with pytest.raises(conversion.ErreurConversion, match={"protege": "protégé", "signe": "signé"}[nom]):
            _alleger(tmp_path / "x.pdf", tmp_path, 3_000)


def test_word_images_allegees_texte_intact(tmp_path):
    d = docx.Document()
    d.add_paragraph("Bonjour été")
    for nom, options in ("a.jpg", {"quality": 95}), ("b.png", {}):
        _photo().save(tmp_path / nom, **options)
        d.add_picture(str(tmp_path / nom))
    d.save(tmp_path / "d.docx")
    sortie, bilan = _alleger(tmp_path / "d.docx", tmp_path, (tmp_path / "d.docx").stat().st_size // 6)
    lu = docx.Document(sortie)
    assert bilan["images"] == 2 and lu.paragraphs[0].text == "Bonjour été" and len(lu.inline_shapes) == 2
    with zipfile.ZipFile(tmp_path / "d.docx") as a, zipfile.ZipFile(sortie) as b:
        assert a.namelist() == b.namelist() and not b.testzip()


def test_opendocument_garde_son_premier_fichier(tmp_path):
    image = io.BytesIO()
    _photo().save(image, "JPEG", quality=95)
    with zipfile.ZipFile(tmp_path / "d.odt", "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("Pictures/a.jpg", image.getvalue())
        z.writestr("content.xml", "<a/>")
    with zipfile.ZipFile(_alleger(tmp_path / "d.odt", tmp_path, 300_000)[0]) as z:
        premier = z.infolist()[0]
        assert premier.filename == "mimetype" and premier.compress_type == zipfile.ZIP_STORED and not premier.extra


@pytest.mark.parametrize("mode", ["RGB", "RGBA"])
def test_png_allege_sans_bandes(mode):
    """En 256 couleurs, un dégradé vu de loin reste un dégradé, et la transparence est exacte."""
    pente = Image.linear_gradient("L").resize((600, 600))
    im = Image.merge("RGB", (pente, pente.rotate(90), Image.new("L", pente.size, 120)))
    if mode == "RGBA":
        im.putalpha(pente)
    octets = allegement._recompresser(im, None, 60, "PNG")
    refaite = Image.open(io.BytesIO(octets)).convert(mode)
    de_loin = [numpy.asarray(i.convert("RGB").reduce(20), int) for i in (im, refaite)]
    assert abs(de_loin[0] - de_loin[1]).mean() < 0.5   # plus de 1 avec des bandes
    if mode == "RGBA":
        assert refaite.getchannel("A").tobytes() == pente.tobytes()


def test_excel_images_allegees_cellules_intactes(tmp_path):
    import openpyxl
    from openpyxl.drawing.image import Image as Dessin
    classeur = openpyxl.Workbook()
    classeur.active.append(["été", 12.5, "=B1*2"])
    _photo().save(tmp_path / "a.png")
    classeur.active.add_image(Dessin(str(tmp_path / "a.png")), "D4")
    classeur.save(tmp_path / "c.xlsx")
    sortie, bilan = _alleger(tmp_path / "c.xlsx", tmp_path, (tmp_path / "c.xlsx").stat().st_size // 5)
    feuille = openpyxl.load_workbook(sortie).active
    assert bilan["images"] == 1 and [c.value for c in feuille[1]][:3] == ["été", 12.5, "=B1*2"] and len(feuille._images) == 1


@pytest.mark.parametrize("ext, images, texte", [("pptx", "ppt/media/", "ppt/slides/slide1.xml"), ("odp", "Pictures/", "content.xml"),
                                                ("odt", "Pictures/", "content.xml"), ("ods", "Pictures/", "content.xml")])
def test_document_seules_les_images_changent(tmp_path, ext, images, texte):
    """Le JPEG et le PNG transparent sont refaits ; le texte, une image abîmée et une vidéo restent à l'octet près."""
    jpg, png, logo = io.BytesIO(), io.BytesIO(), _photo(900)
    _photo().save(jpg, "JPEG", quality=95)
    logo.putalpha(Image.linear_gradient("L").resize(logo.size))
    logo.save(png, "PNG")
    contenu = {texte: "<a>Diapo n° 1, été</a>".encode() * 50, f"{images}a.jpg": jpg.getvalue(), f"{images}b.png": png.getvalue(),
               f"{images}abimee.jpg": b"\xff\xd8" + b"z" * 20_000, f"{images}film.mp4": bytes(range(256)) * 100}
    with zipfile.ZipFile(tmp_path / f"d.{ext}", "w") as z:
        for nom, octets in contenu.items():
            z.writestr(nom, octets)
    sortie, bilan = _alleger(tmp_path / f"d.{ext}", tmp_path, (tmp_path / f"d.{ext}").stat().st_size // 4)
    with zipfile.ZipFile(sortie) as z:
        assert bilan["images"] == 2 and z.namelist() == list(contenu)
        assert [n for n in contenu if z.read(n) != contenu[n]] == [f"{images}a.jpg", f"{images}b.png"]
        with Image.open(z.open(f"{images}a.jpg")) as a, Image.open(z.open(f"{images}b.png")) as b:
            assert (a.format, b.format) == ("JPEG", "PNG") and b.convert("RGBA").getchannel("A").getextrema()[0] < 20   # encore transparent


@pytest.mark.parametrize("ext, signature", [("docx", "_xmlsignatures/sig1.xml"), ("odt", "META-INF/documentsignatures.xml")])
def test_document_signe_refuse(tmp_path, ext, signature):
    with zipfile.ZipFile(tmp_path / f"d.{ext}", "w") as z:
        z.writestr("a.xml", "a" * 50_000)
        z.writestr(signature, "<s/>")
    with pytest.raises(conversion.ErreurConversion, match="signé"):
        _alleger(tmp_path / f"d.{ext}", tmp_path, 10_000)


def test_stl_texte_devient_binaire(tmp_path):
    import trimesh
    boule = trimesh.creation.icosphere(subdivisions=3)
    (tmp_path / "b.stl").write_text(boule.export(file_type="stl_ascii"))
    sortie, _ = _alleger(tmp_path / "b.stl", tmp_path, 100_000)
    assert len(trimesh.load(sortie).faces) == len(boule.faces)
    with pytest.raises(conversion.ErreurConversion, match="3MF"):
        _alleger(sortie, tmp_path / "..", 1_000)


def test_refus_et_format_manquant(tmp_path):
    assert all(allegement.refus(e) for e in ("txt", "csv", "json", "doc", "eml", "glb", "uasset"))
    assert not any(allegement.refus(e) for e in ("png", "heic", "mov", "opus", "pdf", "docx", "xlsx", "odp", "stl"))
    with pytest.raises(conversion.ErreurConversion, match="format de vidéo"):
        allegement.alleger(tmp_path / "v.mp4", tmp_path, lambda p: None, 1, ["jpg"])


def test_croix_arrete_la_video(tmp_path):
    def retiree(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        allegement.alleger(_video(tmp_path / "v.mp4"), tmp_path, retiree, 100_000, TOUS)


def test_par_le_serveur(monkeypatch, tmp_path):
    """Un document s'allège sans LibreOffice, et un son n'a pas d'aperçu."""
    from conversion import bureautique
    monkeypatch.setattr(bureautique, "soffice_exe", lambda: None)
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    _ff("-f", "lavfi", "-i", "anoisesrc=d=5", tmp_path / "été.wav")
    with zipfile.ZipFile(tmp_path / "d.odp", "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.presentation")
        z.writestr("content.xml", "a" * 200_000)
    for nom, attendu in ("été.wav", "été-allege.mp3"), ("d.odp", "d-allege.odp"):
        contenu = (tmp_path / nom).read_bytes()
        assert client.post("/api/detect", data={"debut": (io.BytesIO(contenu), "d"), "fin": (io.BytesIO(contenu[-65536:]), "f"),
                                                "name": nom, "taille": str(len(contenu))}).json["refus_alleger"] is None
        jid = client.post("/api/convert", data={"file": (io.BytesIO(contenu), nom), "exigences": json.dumps({"poids": 90_000, "formats": TOUS})}).json["id"]
        fin = time.time() + 60
        while (t := client.get(f"/api/job/{jid}").json)["status"] == "working" and time.time() < fin:
            time.sleep(0.02)
        assert (t["status"], t["name"]) == ("done", attendu), t
        assert client.get(f"/api/apercu/{jid}/apres").status_code == 404
