"""Défauts trouvés par l'audit : tableaux, Word, photos."""
import gc
import hashlib
import io
import os
import subprocess
import threading
import time
import zipfile

import pytest
from PIL import Image, ImageCms

import conversion
import mise_a_jour
import web
from conversion import convertir, documents, donnees


def test_csv_lignes_inegales_et_long_champ(tmp_path):
    src = tmp_path / "t.csv"
    src.write_text("a;b\n1;2;3\n4\n", encoding="utf-8")
    assert donnees.lire_csv(src) == [{"a": "1", "b": "2", "colonne_3": "3"}, {"a": "4", "b": None, "colonne_3": None}]
    src.write_text("a,b\n" + "x" * 200_000 + ",2\n", encoding="utf-8")
    assert len(donnees.lire_csv(src)[0]["a"]) == 200_000
    src.write_text("", encoding="utf-8")
    assert donnees.lire_csv(src) == []


@pytest.mark.parametrize("texte,attendu", [("nom;ville\nAda;Paris", {"nom": "Ada", "ville": "Paris"}), ("nom\nAda", {"nom": "Ada"}),
                                           ("a\tb\n1\t2", {"a": "1", "b": "2"}), ("a|b\n1|2", {"a": "1", "b": "2"})])
def test_csv_separateur(tmp_path, texte, attendu):
    (tmp_path / "t.csv").write_text(texte, encoding="utf-8")
    assert donnees.lire_csv(tmp_path / "t.csv") == [attendu]


def test_classeur_referme_et_caractere_de_controle(tmp_path):
    donnees.ecrire_xlsx([{"a\x07": "b\x0bc"}], tmp_path / "t.xlsx")
    gc.disable()   # sinon le ramasse-miettes pourrait refermer le classeur à notre place
    try:
        assert donnees.lire_xlsx(tmp_path / "t.xlsx") == [{"a": "bc"}]
        os.remove(tmp_path / "t.xlsx")
    finally:
        gc.enable()


def _numeroter(paragraphe, num, niveau=0):
    pr = paragraphe._p.get_or_add_pPr().get_or_add_numPr()
    pr.get_or_add_numId().val, pr.get_or_add_ilvl().val = num, niveau


def test_word_titre_numerote_listes_et_cellules_fusionnees(tmp_path):
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document()
    formats = {}   # premier numId numéroté, premier numId à puces du modèle
    racine = doc.part.numbering_part.element
    for n in racine.findall(qn("w:num")):
        ref = n.find(qn("w:abstractNumId")).get(qn("w:val"))
        a = next(x for x in racine.findall(qn("w:abstractNum")) if x.get(qn("w:abstractNumId")) == ref)
        formats.setdefault(a.find(qn("w:lvl")).find(qn("w:numFmt")).get(qn("w:val")), int(n.get(qn("w:numId"))))
    _numeroter(doc.add_heading("Chapitre", 1), formats["decimal"])
    _numeroter(doc.add_paragraph("premier"), formats["decimal"])
    _numeroter(doc.add_paragraph("puce"), formats["bullet"])
    _numeroter(doc.add_paragraph("normal"), 0)
    t = doc.add_table(rows=2, cols=2)
    t.cell(0, 0).text = "fusion"
    t.cell(0, 0).merge(t.cell(0, 1))
    doc.save(tmp_path / "t.docx")
    page = convertir(tmp_path / "t.docx", "html", tmp_path).read_text(encoding="utf-8")
    assert "<h1>Chapitre</h1>" in page and page.count("fusion") == 1
    ol, ul = page.index("<ol>"), page.index("<ul>")
    assert ol < page.index("premier") < ul < page.index("puce") and "<p>normal</p>" in page


def test_photo_garde_profil_et_date_sans_le_gps(tmp_path):
    profil = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    exif = Image.Exif()
    exif[0x0112], exif[0x0132] = 6, "2024:05:01 10:00:00"
    exif[0x8769] = {0x9003: "2024:05:01 10:00:00"}
    exif[0x8825] = {1: "N", 2: (48.0, 51.0, 0.0)}
    Image.new("RGB", (40, 20), "red").save(tmp_path / "p.jpg", exif=exif, icc_profile=profil)
    for cible in ("png", "webp", "tiff", "avif"):
        im = Image.open(convertir(tmp_path / "p.jpg", cible, tmp_path))
        e = im.getexif()
        assert im.size == (20, 40) and im.info.get("icc_profile") == profil, cible
        assert e.get_ifd(0x8769)[0x9003] == "2024:05:01 10:00:00" and not e.get_ifd(0x8825) and e.get(0x0112, 1) == 1, cible


def test_image_trop_grande(tmp_path):
    Image.new("L", (10, 16400)).save(tmp_path / "h.png")
    with pytest.raises(conversion.ErreurConversion, match="16383 pixels"):
        convertir(tmp_path / "h.png", "webp", tmp_path)
    assert convertir(tmp_path / "h.png", "jpg", tmp_path).exists()


def test_commentaire_de_cellule_ods_pas_dans_la_valeur():
    from xml.etree import ElementTree
    cellule = ElementTree.fromstring(
        '<t:table-cell xmlns:t="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:x="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        ' xmlns:o="urn:oasis:names:tc:opendocument:xmlns:office:1.0"><o:annotation><x:p>commentaire</x:p></o:annotation><x:p>valeur</x:p></t:table-cell>')
    assert donnees._valeur_ods(cellule, "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}", "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}") == "valeur"


def test_photo_raw_garde_sa_date(tmp_path):
    import fichiers_essai
    for date, attendu in ((b"2024:05:01 10:00:00", "2024:05:01 10:00:00"), (None, None)):
        (tmp_path / "p.dng").write_bytes(fichiers_essai.dng(date=date))
        exif = Image.open(convertir(tmp_path / "p.dng", "jpg", tmp_path)).getexif()
        assert exif.get(0x0132) == exif.get_ifd(0x8769).get(0x9003) == attendu


# --- audit du 25 décembre 2026 -----------------------------------------------------------------------------------
@pytest.fixture
def client(tmp_path, monkeypatch):
    import web
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _par_le_serveur(client, nom, contenu, cible):
    jid = client.post("/api/convert", data={"file": (io.BytesIO(contenu), nom), "target": cible}).json["id"]
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{jid}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done", tache
    return jid, tache["name"]


@pytest.mark.parametrize("pages,attendu", [(1, "doc.v2.png"), (2, "doc.v2.zip")])
def test_nom_telecharge_suit_le_vrai_resultat(client, pages, attendu):
    page, brut = Image.new("RGB", (20, 20)), io.BytesIO()
    page.save(brut, "PDF", save_all=True, append_images=[page] * (pages - 1))
    assert _par_le_serveur(client, "doc.v2.pdf", brut.getvalue(), "png")[1] == attendu


def test_nom_tres_long_raccourci_sur_le_disque_seulement(client):
    import web
    jid, nom = _par_le_serveur(client, "a" * 200 + ".csv", b"a;b\n1;2\n", "json")
    assert nom == "a" * 200 + ".json" and len(web.TACHES[jid]["out"].name) == 85


def test_zip_noms_qui_ne_different_que_par_une_majuscule(client):
    ids = [_par_le_serveur(client, nom, b"a;b\n1;2\n", "json")[0] for nom in ("Photo.csv", "photo.csv")]
    with zipfile.ZipFile(io.BytesIO(client.post("/api/zip", json={"ids": ids}).data)) as z:
        assert z.namelist() == ["Photo.json", "photo (2).json"]


def test_classeur_dont_la_taille_notee_est_fausse(tmp_path):
    donnees.ecrire_xlsx([{"Nom": "Ana", "Age": 3}, {"Nom": "Bob"}], tmp_path / "bon.xlsx")
    with zipfile.ZipFile(tmp_path / "bon.xlsx") as bon, zipfile.ZipFile(tmp_path / "faux.xlsx", "w") as faux:
        for nom in bon.namelist():
            contenu = bon.read(nom)
            if nom.endswith("sheet1.xml"):
                assert b'ref="A1:B3"' in contenu
                contenu = contenu.replace(b'ref="A1:B3"', b'ref="A1"')
            faux.writestr(nom, contenu)
    assert donnees.lire_xlsx(tmp_path / "faux.xlsx") == [{"Nom": "Ana", "Age": 3}, {"Nom": "Bob", "Age": None}]


def test_csv_colonnes_sans_titre(tmp_path):
    (tmp_path / "t.csv").write_text("Nom;;\nAna;1;2\n", encoding="utf-8")
    assert donnees.lire_csv(tmp_path / "t.csv") == [{"Nom": "Ana", "colonne_2": "1", "colonne_3": "2"}]


def test_json_utf16(tmp_path):
    (tmp_path / "t.json").write_text('[{"a": "é"}]', encoding="utf-16")
    assert donnees.lire_json(tmp_path / "t.json") == [{"a": "é"}]
    (tmp_path / "t.json").write_text("[" * 100_000, encoding="utf-8")
    with pytest.raises(conversion.ErreurConversion, match="JSON invalide"):
        donnees.lire_json(tmp_path / "t.json")


@pytest.mark.skipif(os.name != "nt", reason="polices de Windows")
def test_pdf_garde_les_lettres_d_autres_alphabets(tmp_path):
    import pypdfium2
    (tmp_path / "t.md").write_text("Łódź **Привет** *Αθήνα* `Код`", encoding="utf-8")
    with pypdfium2.PdfDocument(convertir(tmp_path / "t.md", "pdf", tmp_path)) as pdf:
        assert pdf[0].get_textpage().get_text_range().split() == ["Łódź", "Привет", "Αθήνα", "Код"]


@pytest.mark.parametrize("tete,ligne,attendu", [("", "[12/01/2024, 10:00] Marie: Bonjour\n", "txt"), ("", "{note} suite\n", "txt"),
                                                ("[", '{"a": 1},\n', "json"), ("", "[", "txt")])   # le dernier : trop imbriqué pour Python
def test_gros_texte_entre_crochets_pas_pris_pour_du_json(tete, ligne, attendu):
    import detection
    debut = (tete + ligne * 100_000).encode()[:detection.TAILLE]
    assert detection.detecter(debut, b"", "discussion.txt") == attendu


def test_tableau_dans_un_tableau_garde_tout_son_texte(tmp_path):
    from docx import Document
    (tmp_path / "t.html").write_text("<table><tr><td>AAA<table><tr><td>BBB<td>CCC</table></td><td>DDD</td></tr></table>"
                                     "<table><td>EEE</td></table><p>FFF</p>", encoding="utf-8")
    doc = Document(convertir(tmp_path / "t.html", "docx", tmp_path))
    assert [[c.text for c in r.cells] for t in doc.tables for r in t.rows] == [["AAA\nBBB\tCCC", "DDD"], ["EEE"]]
    assert doc.paragraphs[-1].text == "FFF"


@pytest.mark.parametrize("chemin", [("gif", "webp"), ("webp", "gif")])
def test_animation_garde_son_rythme(tmp_path, chemin):
    de, vers = chemin
    images = [Image.new("RGB", (20, 20), c) for c in ("red", "green", "blue")]
    images[0].save(tmp_path / f"a.{de}", save_all=True, append_images=images[1:], duration=[100, 200, 300])
    durees = []
    with Image.open(convertir(tmp_path / f"a.{de}", vers, tmp_path)) as im:
        for i in range(im.n_frames):
            im.seek(i)
            im.load()
            durees.append(im.info["duration"])
    assert durees == [100, 200, 300]


def test_video_sans_duree_s_arrete_quand_on_la_retire(tmp_path):
    from conversion import media
    exe = media.ffmpeg_exe()
    video = subprocess.run([exe, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:duration=2", "-c:v", "libvpx",
                            "-f", "webm", "-"], capture_output=True).stdout   # écrite dans un tuyau : durée inconnue
    (tmp_path / "v.webm").write_bytes(video)
    assert media.duree(exe, tmp_path / "v.webm") is None

    def retiree(fraction):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        convertir(tmp_path / "v.webm", "mp4", tmp_path, retiree)
    assert convertir(tmp_path / "v.webm", "mp4", tmp_path).stat().st_size


def test_reglages_ecrits_en_meme_temps(tmp_path, monkeypatch):
    import parametres
    monkeypatch.setattr(parametres, "FICHIER", tmp_path / "parametres.json")
    for _ in range(50):
        parametres.ecrire_parametres({"video_codec": "av1", "sans_limite": False, "video_carte": False})
        fils = [threading.Thread(target=parametres.ecrire_parametres, args=({cle: True},)) for cle in ("sans_limite", "video_carte")]
        [f.start() for f in fils]
        [f.join() for f in fils]
        lus = parametres.lire_parametres()
        assert (lus["video_codec"], lus["sans_limite"], lus["video_carte"]) == ("av1", True, True)


def test_lien_mal_ecrit():
    import telechargement
    assert telechargement.valider_lien("http://[abc").startswith("Lien invalide")


def test_csv_guillemets_doubles_loin_du_debut(tmp_path):
    """Le premier guillemet doublé arrive après le morceau lu pour deviner la forme du fichier."""
    (tmp_path / "a.csv").write_text('"nom","avis"\n' + '"Ada","bien, merci"\n' * 600 + '"Zoé","elle dit ""super"", puis part"\n', encoding="utf-8")
    assert donnees.lire_csv(tmp_path / "a.csv")[-1] == {"nom": "Zoé", "avis": 'elle dit "super", puis part'}


@pytest.mark.parametrize("objet, attendu", [({"nom": "Ada", "enfants": []}, [{"nom": "Ada", "enfants": []}]), ({"nom": "Ada", "tags": ["a"]}, [{"nom": "Ada", "tags": ["a"]}]),
                                            ({"total": 1, "villes": [{"n": 1}]}, [{"n": 1}])])
def test_objet_dont_la_liste_n_est_pas_un_tableau(objet, attendu):
    assert donnees._en_tableau(objet)[0] == attendu


@pytest.mark.parametrize("nom, contenu, laisses", [
    ("a.json", '{"client": "Dupont", "lignes": [{"a": 1}], "total": 3}', ["client", "total"]),
    ("a.json", '{"lignes": [{"a": 1}]}', None), ("a.json", '[{"a": 1}]', None),
    ("a.yaml", "client: Dupont\n2026: x\nlignes:\n  - a: 1\n", ["client", "2026"]),
    ("a.toml", 'client = "Dupont"\n[[lignes]]\na = 1\n', ["client"]),
    ("a.xml", '<rss version="2.0"><channel><title>T</title><item><a>1</a></item><item><a>2</a></item></channel></rss>', ["version", "title"])])
def test_champs_hors_du_tableau_signales(tmp_path, nom, contenu, laisses):
    """Ce qui est à côté de la liste ne va pas dans le tableau : la page doit le dire. En JSON, tout est gardé."""
    (tmp_path / nom).write_text(contenu, encoding="utf-8")
    recus = []
    conversion.convertir(tmp_path / nom, "csv", tmp_path, signaler=recus.append)
    assert recus == ([laisses] if laisses else [])
    if not nom.endswith("json"):
        conversion.convertir(tmp_path / nom, "json", tmp_path, signaler=recus.append)
        assert len(recus) == 1


def test_modele_recupere_une_seule_fois_a_deux(tmp_path, monkeypatch):
    appels, erreurs, chemin = [], [], tmp_path / "modele.bin"

    def telecharger(url, tmp, timeout, progression):
        appels.append(url)
        time.sleep(0.3)
        tmp.write_bytes(b"modele")
    monkeypatch.setattr(mise_a_jour, "_telecharger", telecharger)

    def image():
        try:
            conversion._recuperer_modele(chemin, "x", hashlib.sha256(b"modele").hexdigest(), "Raté.", lambda p: None)
        except Exception as e:
            erreurs.append(e)
    fils = [threading.Thread(target=image) for _ in range(2)]
    [f.start() for f in fils]
    [f.join() for f in fils]
    assert appels == ["x"] and not erreurs and chemin.read_bytes() == b"modele"


def test_recevoir_ne_laisse_rien_apres_une_erreur(client, monkeypatch):
    def casse(*a):
        raise OSError("bloqué")
    monkeypatch.setattr(web, "_decrire", casse)
    assert client.post("/api/recevoir", data={"file": (io.BytesIO(b"x"), "a.mp4")}, base_url="http://127.0.0.1:47815").status_code == 500
    assert [p.name for p in web.TRAVAIL.iterdir()] == [".verrou"]
