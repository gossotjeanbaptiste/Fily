"""YAML, TOML, XML, EPUB, sous-titres et archives : lecture, conversion, et refus propres."""
import io
import json
import tarfile
import time
import zipfile

import pytest

import conversion
import detection
import formats
import web
from conversion import convertir


def _ecrire(tmp_path, nom, contenu):
    chemin = tmp_path / nom
    chemin.write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode("utf-8"))
    return chemin


def _json(tmp_path, nom, contenu):
    return json.loads(convertir(_ecrire(tmp_path, nom, contenu), "json", tmp_path).read_text(encoding="utf-8"))


# --- Données

def test_yaml_garde_la_structure_et_les_valeurs(tmp_path):
    texte = 'pays: no\nheure: 12:30\ncode: 01000\ndate: 2024-05-01\nvrai: true\nrien:\nn: -3\nhexa: 0x1F\nprix: 1.5e2\nliste: [a, {b: é}]\nbase: &b {x: 1}\ncopie: {<<: *b, y: 2}\n'
    assert _json(tmp_path, "c.yml", texte) == {
        "pays": "no", "heure": "12:30", "code": "01000", "date": "2024-05-01", "vrai": True, "rien": None, "n": -3, "hexa": 31,
        "prix": 150.0, "liste": ["a", {"b": "é"}], "base": {"x": 1}, "copie": {"x": 1, "y": 2}}
    assert _json(tmp_path, "d.yaml", "a: 1\n---\na: 2\n") == [{"a": 1}, {"a": 2}]


def test_toml_et_xml(tmp_path):
    assert _json(tmp_path, "c.toml", 'nom = "Été"\n[serveur]\nport = 80\nle = 2024-05-01\n') == {"nom": "Été", "serveur": {"port": 80, "le": "2024-05-01"}}
    xml = '<?xml version="1.0" encoding="ISO-8859-1"?><r xmlns:p="urn:x" v="1"><p:a>Été</p:a><b/><c>1</c><c k="2">3<d/>4</c></r>'
    assert _json(tmp_path, "c.xml", xml.encode("latin-1")) == {"r": {"@v": "1", "a": "Été", "b": None, "c": ["1", {"@k": "2", "d": None, "#text": "3 4"}]}}


@pytest.mark.parametrize("nom, texte", [
    ("t.yaml", "- {ville: Nancy, n: 1}\n- {ville: Metz, n: 2}\n"),
    ("t.toml", '[[villes]]\nville = "Nancy"\nn = 1\n[[villes]]\nville = "Metz"\nn = 2\n'),
    ("t.xml", "<flux v='2'><canal><titre>x</titre><i><ville>Nancy</ville><n>1</n></i><i><ville>Metz</ville><n>2</n></i></canal></flux>")])
def test_une_liste_devient_un_tableau(tmp_path, nom, texte):
    assert convertir(_ecrire(tmp_path, nom, texte), "csv", tmp_path).read_text(encoding="utf-8-sig").split() == ["ville,n", "Nancy,1", "Metz,2"]


@pytest.mark.parametrize("nom, texte, message", [
    ("x.yaml", "a: 1\nb: [1, 2\nc: 3\n", "YAML invalide, vers la ligne"), ("x.yaml", "? [1, 2]\n: 3\n", "YAML invalide|n'existent pas"),
    ("x.yaml", "&a [*a]\n", "n'existent pas en JSON"), ("x.yaml", "!!python/object/apply:os.system ['echo']\n", "YAML invalide"),
    ("x.toml", "a = \n", "TOML invalide"), ("x.xml", "<a><b></a>", "XML invalide")])
def test_donnees_abimees(tmp_path, nom, texte, message):
    with pytest.raises(conversion.ErreurConversion, match=message):
        convertir(_ecrire(tmp_path, nom, texte), "json", tmp_path)


def test_yaml_aux_references_imbriquees(tmp_path):
    """Dix lignes en vaudraient des milliards : refusé tout de suite. Des références ordinaires passent."""
    def niveaux(n, ligne):
        return "a0: &a0 {k: xxxxxxxxxx}\n" + "".join(f"a{i}: &a{i} " + ligne.replace("*", f"*a{i - 1}") + "\n" for i in range(1, n))
    for enorme in (niveaux(12, "[*, *, *, *, *, *, *, *, *]"), niveaux(40, "{<<: [*, *]}")):
        with pytest.raises(conversion.ErreurConversion, match="énorme"):
            _json(tmp_path, "x.yaml", enorme)
    assert len(_json(tmp_path, "x.yaml", "base: &b {x: 1}\nliste:\n" + "  - *b\n" * 5000)["liste"]) == 5000


def test_yaml_sans_liste_ne_devient_pas_un_tableau(tmp_path):
    with pytest.raises(conversion.ErreurConversion, match="liste d'objets"):
        convertir(_ecrire(tmp_path, "x.yaml", "- 1\n- 2\n"), "csv", tmp_path)


# --- Détection

def _tar(mode="w", nom="a.txt"):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode=mode) as t:
        i = tarfile.TarInfo(nom)
        i.size, i.mtime = 7, 1_700_000_000
        t.addfile(i, io.BytesIO(b"bonjour"))
    return b.getvalue()


SRT = "1\n00:00:01,000 --> 00:00:02,500\n<i>Été</i> à deux\nlignes\n\n2\n01:00:03,000 --> 01:00:04,000\nFin\n"


@pytest.mark.parametrize("nom, contenu, attendu", [
    ("a", "<?xml version='1.0'?><a/>", "xml"), ("a.xml", "<a/>", "xml"), ("a", "<?xml version='1.0'?>\n<!DOCTYPE html><html xmlns='x'></html>", "html"),
    ("a", "<?xml version='1.0'?><svg xmlns='http://www.w3.org/2000/svg'/>", "svg"), ("a.yml", "a: 1", "yaml"), ("a.toml", "a = 1", "toml"),
    ("a.txt", SRT, "srt"), ("a", "WEBVTT\n\n00:01.000 --> 00:02.000\nx", "vtt"), ("a.ssa", "[Script Info]\nTitle: x", "ssa"), ("a", "[Script Info]\nTitle: x", "ass"),
    ("a", _tar(), "tar"), ("a.tar.gz", _tar("w:gz"), "tgz"), ("a.gz", __import__("gzip").compress(b"x" * 900), "gzip"), ("a.log", "a: 1\nb = 2", "txt")], ids=lambda v: v if isinstance(v, str) and len(v) < 20 else "contenu")
def test_reconnus(nom, contenu, attendu):
    contenu = contenu if isinstance(contenu, bytes) else contenu.encode()
    assert detection.detecter(contenu, b"", nom) == attendu


def test_extensions_justes_et_gz_simple_refuse():
    assert not web._decrire("tgz", "a.tar.gz")["mismatch"] and not web._decrire("yaml", "a.yml")["mismatch"]
    assert web._decrire("yaml", "a.yml")["targets"] == ["json", "csv", "xlsx"]


# --- EPUB

def _epub(tmp_path, nom="livre.epub", chiffre=None, casse=False):
    chemin = tmp_path / nom
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/l.opf"/></rootfiles></container>')
        if chiffre:
            z.writestr("META-INF/encryption.xml", f'<encryption xmlns:e="http://www.w3.org/2001/04/xmlenc#"><e:EncryptedData><e:CipherData><e:CipherReference URI="{chiffre}"/></e:CipherData></e:EncryptedData></encryption>')
        z.writestr("OEBPS/l.opf", '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>L\'Été</dc:title></metadata>'
                   '<manifest><item id="b" href="t/deux.xhtml"/><item id="a" href="t/un%20.xhtml"/><item id="s" href="s.css"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        page = '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title><script src="x"/></head><body><a id="p1"/><h1>%s</h1><p>Texte <em>fin</em> <a href="deux.xhtml#n">suite</a> <a href="https://exemple.fr">site</a></p><img src="i.png" alt="carte"/></body></html>'
        z.writestr("OEBPS/t/un .xhtml", page % "Premier")
        if not casse:
            z.writestr("OEBPS/t/deux.xhtml", page % "Second")
    return chemin


@pytest.mark.parametrize("cible", formats.cibles("epub"))
def test_epub_dans_l_ordre(tmp_path, cible):
    source = _epub(tmp_path)
    assert detection.detecter_fichier(source, "livre") == "epub"
    sortie = convertir(source, cible, tmp_path)
    if cible == "pdf":
        import pypdfium2
        texte = "".join(p.get_textpage().get_text_range() for p in pypdfium2.PdfDocument(sortie))
    elif cible == "docx":
        import docx
        texte = "\n".join(p.text for p in docx.Document(sortie).paragraphs)
    else:
        texte = sortie.read_text(encoding="utf-8")
    assert texte.index("Premier") < texte.index("Second") and "carte" in texte
    if cible == "html":
        assert "<title>L&#x27;Été</title>" in texte and 'href="deux' not in texte and 'href="https://exemple.fr"' in texte and '<a id="p1"></a>' in texte


def test_epub_protege_ou_abime(tmp_path):
    with pytest.raises(conversion.ErreurConversion, match="DRM"):
        convertir(_epub(tmp_path, chiffre="OEBPS/t/deux.xhtml"), "txt", tmp_path)
    assert convertir(_epub(tmp_path, chiffre="OEBPS/police.otf"), "txt", tmp_path).exists()   # police masquée : pas un verrou
    with pytest.raises(conversion.ErreurConversion, match="abîmé"):
        convertir(_epub(tmp_path, casse=True), "txt", tmp_path)


# --- Sous-titres

@pytest.mark.parametrize("brut", [SRT.encode("utf-8"), SRT.encode("cp1252"), SRT.encode("utf-16")], ids=["utf-8", "windows", "utf-16"])
def test_sous_titres(tmp_path, brut):
    source = _ecrire(tmp_path, "film.srt", brut)
    for cible in ("vtt", "ass"):
        sortie = convertir(source, cible, tmp_path)
        texte = sortie.read_text(encoding="utf-8")
        assert "Été" in texte and "01:00:03" in texte.replace(",1:00", ",01:00")
        retour = convertir(sortie.rename(tmp_path / f"r.{cible}"), "srt", tmp_path).read_text(encoding="utf-8")
        assert retour.strip() == SRT.strip()
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith("utf8")) == []


# --- Archives

NOMS = {"Été à la mer/note déjà vu.txt": "é".encode() * 3000, "日本.txt": b"x", "vide.txt": b""}
DATE = 1_700_000_000


def _archive(tmp_path, ext):
    chemin = tmp_path / f"a.{ext}"
    if ext == "zip":
        with zipfile.ZipFile(chemin, "w") as z:
            for n, c in NOMS.items():
                z.writestr(zipfile.ZipInfo(n, time.localtime(DATE)[:6]), c)
            z.mkdir("dossier vide")
        return chemin
    if ext == "7z":
        import os
        import py7zr
        racine = tmp_path / "src"
        for n, c in NOMS.items():
            (racine / n).parent.mkdir(parents=True, exist_ok=True)
            (racine / n).write_bytes(c)
            os.utime(racine / n, (DATE, DATE))
        (racine / "dossier vide").mkdir()
        with py7zr.SevenZipFile(chemin, "w") as z:
            for enfant in racine.iterdir():
                z.writeall(enfant, enfant.name)
        return chemin
    with tarfile.open(chemin, "w:gz" if ext == "tgz" else "w") as t:
        for n, c in NOMS.items():
            i = tarfile.TarInfo(f"./{n}")
            i.size, i.mtime = len(c), DATE
            t.addfile(i, io.BytesIO(c))
        i = tarfile.TarInfo("./dossier vide")
        i.type = tarfile.DIRTYPE
        t.addfile(i)
    return chemin


@pytest.mark.parametrize("ext, cible", [(e, c) for e in ("zip", "7z", "tar", "tgz") for c in formats.cibles(e)])
def test_archives(tmp_path, ext, cible):
    source = _archive(tmp_path, ext)
    assert detection.detecter_fichier(source, "sans_nom") == ext
    sortie = convertir(source, cible, tmp_path)
    if cible == "zip":
        with zipfile.ZipFile(sortie) as z:
            lus = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
            dates = {time.mktime((*i.date_time, 0, 0, -1)) for i in z.infolist() if not i.is_dir()}
            assert "dossier vide/" in z.namelist()
    else:
        with tarfile.open(sortie) as t:
            lus = {m.name: t.extractfile(m).read() for m in t if m.isfile()}
            dates = {m.mtime for m in t if m.isfile()}
            assert "dossier vide" in t.getnames()
    assert lus == NOMS and all(abs(d - DATE) <= 2 for d in dates)
    assert not [p for p in tmp_path.iterdir() if p.is_dir() and p.name not in ("src",)]   # rien d'extrait ne reste


def test_archives_refusees(tmp_path):
    with pytest.raises(conversion.ErreurConversion, match="dangereux"):
        convertir(_ecrire(tmp_path, "a.tar", _tar(nom="../../piege.txt")), "zip", tmp_path)
    with pytest.raises(conversion.ErreurConversion, match="abîmée"):
        convertir(_ecrire(tmp_path, "b.tgz", _tar("w:gz")[:60]), "zip", tmp_path)
    with pytest.raises(conversion.ErreurConversion, match="abîmée"):
        convertir(_ecrire(tmp_path, "c.7z", b"7z\xbc\xaf\x27\x1c" + b"\x00" * 50), "zip", tmp_path)
    import py7zr
    secret = _ecrire(tmp_path, "s.txt", "secret")
    for liste_chiffree in (False, True):
        with py7zr.SevenZipFile(tmp_path / "d.7z", "w", password="abc") as z:
            z.set_encrypted_header(liste_chiffree)
            z.write(secret, "s.txt")
        with pytest.raises(conversion.ErreurConversion, match="mot de passe"):
            convertir(tmp_path / "d.7z", "zip", tmp_path)
    protege = bytearray(_archive(tmp_path, "zip").read_bytes())
    protege[protege.index(b"PK\x01\x02") + 8] |= 1   # drapeau « chiffré » de la première entrée
    with pytest.raises(conversion.ErreurConversion, match="mot de passe"):
        convertir(_ecrire(tmp_path, "e.zip", bytes(protege)), "tgz", tmp_path)


def test_croix_pendant_une_archive(tmp_path):
    def retiree(fraction):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        convertir(_archive(tmp_path, "zip"), "tgz", tmp_path, retiree)


def test_nom_rendu_par_le_serveur(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    jid = client.post("/api/convert", data={"file": (io.BytesIO(_tar("w:gz")), "photos.tar.gz"), "target": "zip"}).json["id"]
    fin = time.time() + 20
    while (t := client.get(f"/api/job/{jid}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert t["status"] == "done" and t["name"] == "photos.zip"
