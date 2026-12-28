"""Refus clairs et cas rares : fichier abîmé, programme absent, page fermée entre-temps, façon d'écrire peu courante. Chaque
fois, un message compréhensible et rien qui traîne."""
import io
import json
import os
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, NumberObject

import conversion
import detection
import web
from conversion import allegement, archives, convertir, donnees, infos, lecture, media, pdf, sous_titres, transcription
from test_infos import XMP, _exif, _image, _lire, _photo, _retirer
from test_page_pdf import _pdf

ERREUR = conversion.ErreurConversion


def _rien(*a, **o):
    pass


def _leve(erreur):
    def f(*a, **o):
        raise erreur
    return f


def _ecrire(tmp_path, nom, contenu):
    (tmp_path / nom).write_bytes(contenu)
    return tmp_path / nom


# --- infos cachées -----------------------------------------------------------------------------------------------

def test_infos_mal_retirees_aucune_copie(tmp_path, monkeypatch):
    """La dernière sécurité : si le retrait rate, la copie est effacée au lieu d'être donnée comme propre."""
    source = _photo(tmp_path, "jpg")
    monkeypatch.setattr(infos, "_jpeg_sans", lambda octets, exif: (octets, 0))
    with pytest.raises(ERREUR, match="n'ont pas pu être retirées"):
        _retirer(source)
    assert not list((tmp_path / "sortie").iterdir())


@pytest.mark.parametrize("casse, attendu", [(lambda *a: (b"plus une image", 0), ERREUR), (_leve(ValueError("bancal")), ERREUR),
                                            (_leve(OSError("image coupée")), ERREUR), (_leve(OSError(28, "disque plein")), OSError)])
def test_copie_illisible(tmp_path, monkeypatch, casse, attendu):
    source = _photo(tmp_path, "jpg")
    monkeypatch.setattr(infos, "_jpeg_sans", casse)
    with pytest.raises(attendu):
        _retirer(source)


def test_infos_illisibles(tmp_path, monkeypatch):
    with pytest.raises(ERREUR, match="illisibles"):
        infos.lire_infos(_ecrire(tmp_path, "a.jpg", b"pas une photo"))
    monkeypatch.setattr(infos, "_lire_image", _leve(ValueError("bancal")))
    with pytest.raises(ERREUR, match="illisibles"):
        infos.lire_infos(_photo(tmp_path, "jpg"))
    monkeypatch.setattr(infos, "_lire_image", _leve(OSError(28, "disque plein")))   # pas la faute du fichier : l'erreur reste telle quelle
    with pytest.raises(OSError, match="disque plein"):
        infos.lire_infos(_photo(tmp_path, "jpg"))


def test_infos_pdf_protege_ou_signe(tmp_path):
    w = PdfWriter(clone_from=io.BytesIO(_pdf(["A"])))
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/SigFlags"): NumberObject(3)})
    w.write(tmp_path / "signe.pdf")
    assert "signé" in infos.lire_infos(tmp_path / "signe.pdf")[1]
    w = PdfWriter(clone_from=io.BytesIO(_pdf(["A"])))
    w.encrypt("", "maitre", algorithm="AES-256")   # s'ouvre sans mot de passe, mais ses droits sont limités
    w.write(tmp_path / "protege.pdf")
    with pytest.raises(ERREUR, match="protégé"):
        infos.lire_infos(tmp_path / "protege.pdf")


def test_gps_sans_position(tmp_path):
    exif = Image.Exif()
    exif[0x8825] = {6: 212.5}   # l'altitude seule
    _image().save(tmp_path / "a.jpg", exif=exif)
    assert _lire(tmp_path / "a.jpg") == {"lieu": "données GPS sans position lisible"}
    assert _lire(_retirer(tmp_path / "a.jpg")) == {}


@pytest.mark.parametrize("ext", ["jpg", "png", "webp", "heic", "avif"])
def test_garder_le_lieu(tmp_path, ext):
    lu = _lire(_retirer(_photo(tmp_path, ext), ["lieu"]))
    assert set(lu) == {"lieu"} and lu["lieu"].startswith("48.69210, -6.18440")


def test_iptc_lu_et_retire(tmp_path):
    """Les infos des photos de presse, écrites par Photoshop."""
    def champ(numero, texte):
        return b"\x1c\x02" + bytes([numero]) + len(texte).to_bytes(2, "big") + texte
    iptc = champ(80, b"Camille Martin") + champ(90, b"Nancy")
    bloc = b"Photoshop 3.0\0" + b"8BIM\x04\x04\0\0" + len(iptc).to_bytes(4, "big") + iptc + b"\0" * (len(iptc) % 2)
    brut = io.BytesIO()
    _image().save(brut, "JPEG")
    source = _ecrire(tmp_path, "a.jpg", b"\xff\xd8\xff\xed" + (len(bloc) + 2).to_bytes(2, "big") + bloc + brut.getvalue()[2:])
    assert _lire(source) == {"lieu": "Nancy", "auteur": "Camille Martin"}
    assert b"Camille" not in _retirer(source).read_bytes()
    assert _lire(_retirer(source, ["auteur"])) == {"auteur": "Camille Martin"}


def test_valeurs_ecrites_autrement():
    assert infos._propre(("Camille", "", b"Martin")) == "Camille, Martin"
    assert infos._propre("Élodie") == "Élodie" and infos._propre("Élodie 日本") == "Élodie 日本"
    assert infos._propre("Élodie".encode().decode("latin-1")) == "Élodie"   # UTF-8 lu en latin-1 par Pillow
    assert infos._propre(b"ASCII\0\0\0Chez moi\0\0") == "Chez moi"
    assert infos._propre(b"UNICODE\0" + "Chez Élodie".encode("utf-16-le")) == "Chez Élodie"


def test_xmp_piege_ignore():
    assert infos._lire_xmp(XMP)["auteur"] == ["Camille Martin"]
    assert infos._lire_xmp(b"<!DOCTYPE x [<!ENTITY a 'b'>]>" + XMP) == {} == infos._lire_xmp(b"<x:xmpmeta>coupe")


def test_jpeg_remplissage_abime_ou_exif_trop_long(tmp_path):
    brut = io.BytesIO()
    _image().save(brut, "JPEG", exif=_exif())
    octets = brut.getvalue()
    remplie = _ecrire(tmp_path, "a.jpg", b"\xff\xd8\xff\xff\xff" + octets[2:])   # des FF de trop entre deux morceaux : permis
    assert _lire(_retirer(remplie)) == {}
    with pytest.raises(ERREUR, match="abîmée"):
        infos._jpeg_sans(b"\xff\xd8\0\0" + octets[2:], None)
    with pytest.raises(ERREUR, match="trop longues"):
        infos._jpeg_sans(octets, b"x" * 65_001)


def _boite(genre, contenu, large=False):
    if large:   # taille sur 64 bits, comme les gros fichiers
        return b"\0\0\0\1" + genre + (len(contenu) + 16).to_bytes(8, "big") + contenu
    return (len(contenu) + 8).to_bytes(4, "big") + genre + contenu


def _heic(version, methode=0, morceaux=1, infe=2):
    """HEIC minimal : un seul élément, son Exif, décrit par une boîte iloc de cette version."""
    exif = b"\0\0\0\0" + b"NUMERO-77" * 10
    entete = _boite(b"ftyp", b"heic\0\0\0\0")
    numero = (1).to_bytes(4 if infe == 3 else 2, "big")
    liste = _boite(b"iinf", b"\0\0\0\0\0\1" + _boite(b"infe", bytes([infe, 0, 0, 0]) + numero + b"\0\0Exif\0"))

    def meta(place):
        large = 4 if version == 2 else 2
        un = place.to_bytes(4, "big") + len(exif).to_bytes(4, "big")
        contenu = (bytes([version, 0, 0, 0, 0x44, 0]) + (1).to_bytes(large, "big") + (1).to_bytes(large, "big")
                   + (methode.to_bytes(2, "big") if version else b"") + b"\0\0" + morceaux.to_bytes(2, "big") + un * morceaux)
        return _boite(b"meta", b"\0\0\0\0" + liste + _boite(b"iloc", contenu))
    return entete + meta(len(entete) + len(meta(0)) + 8) + _boite(b"mdat", exif)


@pytest.mark.parametrize("version, infe", [(0, 2), (1, 2), (2, 3)])
def test_heic_toutes_les_versions(version, infe):
    avant = _heic(version, infe=infe)
    apres = infos._heif_sans(avant, None)
    assert b"NUMERO-77" in avant and b"NUMERO" not in apres and len(apres) == len(avant)   # rien ne bouge : écrasé sur place


def test_heic_range_autrement():
    for bancal in (_heic(1, methode=1), _heic(0, morceaux=2)):
        with pytest.raises(ERREUR, match="ne sait pas encore"):
            infos._heif_sans(bancal, None)
    with pytest.raises(ERREUR, match="ne tiennent plus"):
        infos._heif_sans(_heic(0), b"x" * 200)


@pytest.mark.parametrize("large", [False, True])
def test_heic_anime_perd_sa_video(tmp_path, large):
    source = _photo(tmp_path, "heic")
    source.write_bytes(source.read_bytes() + _boite(b"mpvd", b"video cachee Nancy" * 50, large))
    copie = _retirer(source)
    assert b"cachee" not in copie.read_bytes() and Image.open(copie).size == Image.open(source).size


@pytest.mark.parametrize("reste", [(9999).to_bytes(4, "big") + b"mpvdNancy cachee", b"Nancy cachee", b"abc"])
def test_heic_au_bout_coupe(tmp_path, reste):
    """Une vidéo de photo animée coupée en route, ou des octets ajoutés : illisibles, mais leur texte ne doit pas rester."""
    source = _photo(tmp_path, "heic")
    entiere = source.read_bytes()
    source.write_bytes(entiere + reste)
    copie = _retirer(source)
    assert len(copie.read_bytes()) == len(entiere) and Image.open(copie).size == Image.open(source).size


def test_boites_tronquees():
    assert list(infos._boites(_boite(b"mdat", b"abc", True), 0, 19)) == [(b"mdat", 0, 16, 19)]
    assert [b[0] for b in infos._boites(_boite(b"ftyp", b"abc") + b"\0\0\xff\xffmdat", 0, 19)] == [b"ftyp"]
    assert list(infos._boites(b"\0\0\0\0mdatreste", 0, 13)) == [(b"mdat", 0, 8, 13)]   # taille 0 : jusqu'au bout


def test_pdf_auteur_du_seul_xmp_et_photo_bancale(tmp_path):
    from pypdf.generic import DecodedStreamObject
    w = PdfWriter(clone_from=io.BytesIO(_pdf(["A"])))
    w.metadata = None
    xmp, photo = DecodedStreamObject(), DecodedStreamObject()
    xmp.set_data(XMP)
    photo.set_data(b"\xff\xd8pas un jpeg")
    photo[NameObject("/Filter")] = NameObject("/DCTDecode")
    w._root_object[NameObject("/Metadata")] = w._add_object(xmp)
    w.pages[0][NameObject("/Photo")] = w._add_object(photo)
    w.write(tmp_path / "a.pdf")
    assert _lire(_retirer(tmp_path / "a.pdf", ["auteur"])) == {"auteur": "Camille Martin"}
    copie = _retirer(tmp_path / "a.pdf")
    assert _lire(copie) == {} and PdfReader(copie).pages[0].extract_text().strip() == "A"


# --- lecture de Windows ------------------------------------------------------------------------------------------

def _faux_powershell(monkeypatch, corps):
    vrai = subprocess.Popen
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **o: vrai([sys.executable, "-c", corps], **o))


@pytest.mark.parametrize("code, message", [(3, "n'est plus installée"), (1, "n'a pas répondu")])
def test_lecture_en_echec(monkeypatch, code, message):
    _faux_powershell(monkeypatch, f"import sys; sys.exit({code})")
    with pytest.raises(ERREUR, match=message):
        lecture._powershell()


def test_lecture_arretee_ou_absente(monkeypatch, tmp_path):
    _faux_powershell(monkeypatch, "import time; print('page', flush=True); time.sleep(60)")
    debut = time.monotonic()
    with pytest.raises(ERREUR, match="Retiré"):
        lecture._powershell(page_lue=_leve(ERREUR("Retiré de la liste.")))
    assert time.monotonic() - debut < 20   # powershell arrêté tout de suite
    monkeypatch.undo()
    monkeypatch.setenv("SYSTEMROOT", str(tmp_path))
    with pytest.raises(ERREUR, match="introuvable"):
        lecture._powershell()


# --- PDF ---------------------------------------------------------------------------------------------------------

def test_pdf_abime(tmp_path, monkeypatch):
    bancal = _ecrire(tmp_path, "bancal.pdf", b"%PDF-1.7\nrien d'autre")
    with pytest.raises(ERREUR, match="ne peut pas y ajouter le texte"):
        lecture.creer_texte(bancal, tmp_path, _rien, [], [], "pdf", "a")
    with pytest.raises(ERREUR, match="Un des PDF est abîmé"):
        pdf.assembler_pdf(tmp_path, _rien, {"a": bancal}, [("a", 0, 0, None)])
    bon = _ecrire(tmp_path, "bon.pdf", _pdf(["A", "B"]))
    with pytest.raises(ERREUR, match="Retiré"):   # la croix n'est pas prise pour un fichier abîmé
        pdf.assembler_pdf(tmp_path, _leve(ERREUR("Retiré de la liste.")), {"a": bon}, [("a", 0, 0, None)])
    page = {"texte": "", "rangees": None}
    with pytest.raises(ERREUR, match="Retiré"):
        lecture.creer_texte(bon, tmp_path, _leve(ERREUR("Retiré de la liste.")), [page, page], ["", ""], "pdf", "a")
    monkeypatch.setattr(pdf, "_signe", _leve(ValueError("bancal")))   # pdfium le montre, pypdf bute dessus
    with pytest.raises(ERREUR, match="ne peut pas le réécrire"):
        pdf.preparer_pdf(bon, "pdf")
    with pytest.raises(ERREUR, match="ne peut pas le réécrire"):
        allegement.alleger_pdf(bon, tmp_path, _rien, 10)
    monkeypatch.setattr(pdf, "_signe", _leve(MemoryError()))
    with pytest.raises(MemoryError):
        pdf.preparer_pdf(bon, "pdf")


def test_pdf_sans_page_ou_pages_perdues(tmp_path, monkeypatch):
    PdfWriter().write(tmp_path / "vide.pdf")
    with pytest.raises(ERREUR):
        pdf.preparer_pdf(tmp_path / "vide.pdf", "pdf")
    import pypdf

    class Court(PdfReader):
        pages = []
    monkeypatch.setattr(pypdf, "PdfReader", Court)   # pypdf y voit moins de pages que pdfium
    with pytest.raises(ERREUR, match="ne peut pas le réécrire"):
        pdf.preparer_pdf(_ecrire(tmp_path, "bon.pdf", _pdf(["A", "B"])), "pdf")


def test_alleger_pdf_deja_leger_ou_pages_perdues(tmp_path, monkeypatch):
    source = _ecrire(tmp_path, "a.pdf", _pdf(["A", "B"]))
    sortie, _ = allegement.alleger_pdf(source, tmp_path, _rien, 10_000_000)
    assert sortie == source
    monkeypatch.setattr(allegement, "_premier_niveau", lambda *a: (_pdf(["A"]), 1))
    with pytest.raises(ERREUR, match="ne peut pas le réécrire"):   # une page de moins : jamais donné
        allegement.alleger_pdf(source, tmp_path, _rien, 10)


# --- ffmpeg et whisper -------------------------------------------------------------------------------------------

SRT = b"1\n00:00:00,000 --> 00:00:01,000\nBonjour\n"
LIGNE = [{"debut": 0, "fin": 1, "texte": "a"}]


def test_ffmpeg_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(media, "ffmpeg_exe", lambda: None)
    srt, film = _ecrire(tmp_path, "a.srt", SRT), tmp_path / "a.mp4"
    for faire in (lambda: media.convertir_media(film, tmp_path / "b.mkv", "mkv", _rien), lambda: media.couper_media(film, tmp_path, _rien, 0, 1, True),
                  lambda: sous_titres.convertir_sous_titres(srt, tmp_path / "b.vtt"),
                  lambda: transcription.creer_sous_titres(film, tmp_path, _rien, LIGNE, "video", "fr")):
        with pytest.raises(ERREUR, match="ffmpeg est introuvable"):
            faire()


def test_ffmpeg_en_echec(tmp_path, monkeypatch):
    film = tmp_path / "a.mp4"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1", "-f", "lavfi", "-i", "sine=d=1", str(film)], check=True)
    monkeypatch.setattr(media, "_lancer", lambda *a: "Invalid data found when processing input")
    monkeypatch.setattr(transcription, "whisper_exe", lambda: "whisper-cli.exe")
    monkeypatch.setattr(conversion, "_recuperer_modele", lambda chemin, *a: chemin)
    (tmp_path / "coupe.mp4").write_bytes(b"moitie")
    for faire in (lambda: media.couper_media(film, tmp_path, _rien, 0, 1, False), lambda: transcription.creer_sous_titres(film, tmp_path, _rien, LIGNE, "video", "fr"),
                  lambda: transcription.transcrire(film, tmp_path, _rien, "fr", "rapide")):
        with pytest.raises(ERREUR):
            faire()
    assert not (tmp_path / "coupe.mp4").exists()   # pas de fichier à moitié écrit
    with pytest.raises(ERREUR, match="abîmés"):
        sous_titres.convertir_sous_titres(_ecrire(tmp_path, "a.srt", SRT), tmp_path / "b.vtt")
    assert not (tmp_path / "utf8.srt").exists()


def test_modele_de_voix_sur_un_autre_disque(tmp_path, monkeypatch):
    """Sans chemin relatif possible, whisper reçoit le chemin entier."""
    vrai = subprocess.Popen
    corps = ("import json, sys; a = sys.argv; json.dump({'result': {'language': 'fr'}, 'transcription': [{'offsets': {'from': 0, 'to': 1000}, "
             "'text': a[a.index('-m') + 1]}]}, open('ecoute.json', 'w'))")
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **o: vrai([sys.executable, "-c", corps, *cmd[1:]], **o))
    monkeypatch.setattr(os.path, "relpath", _leve(ValueError("autre disque")))
    _, lignes = transcription._ecouter("whisper-cli.exe", tmp_path / "modele.bin", tmp_path / "son.wav", "fr", _rien)
    assert lignes[0]["texte"] == str(tmp_path / "modele.bin")


def test_choix_de_pistes():
    def piste(i, genre, codec, **p):
        return {"index": i, "genre": genre, "codec": codec, "largeur": 64, "hauteur": 64, "ips": 25, "debit": 1, "canaux": 2, "frequence": 1,
                "langue": None, "forcee": False, "image": False, **p}
    pistes = [piste(0, "video", "h264"), piste(1, "sous_titre", "mov_text", langue="fre", forcee=True), piste(2, "sous_titre", "ass"),
              piste(3, "sous_titre", "hdmv_pgs_subtitle", image=True)]
    args, _ = media._carte(pistes, {"sous_titres": [1, 2, 3]}, "mkv", "a.mkv")
    assert [args[args.index(f"-c:s:{i}") + 1] for i in range(3)] == ["srt", "copy", "copy"]   # un MKV ne prend pas le mov_text
    assert args[args.index("-disposition:s:0") + 1] == "forced"
    args, _ = media._carte(pistes, {"sous_titres": [1]}, "mov", "a.mov")
    assert args[-1] == f"language={media.LANGUE_MOV['fre']}"
    with pytest.raises(ERREUR, match="pas de piste audio"):
        media._carte(pistes, {}, "mp3", "a.mp4")
    with pytest.raises(ERREUR, match="Nom de fichier inattendu"):   # il entrerait dans un filtre de ffmpeg
        media._carte(pistes, {"incruster": 1}, "mp4", "a':b.mkv")


# --- archives, données et modèles --------------------------------------------------------------------------------

@pytest.mark.parametrize("cible", ["zip", "tgz"])
def test_zip_sans_date(tmp_path, cible):
    i = zipfile.ZipInfo("a.txt")
    i.date_time = (1980, 0, 0, 0, 0, 0)
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr(i, "bonjour")
    sortie = tmp_path / f"b.{cible}"
    archives.convertir_archive(tmp_path / "a.zip", sortie, cible)
    if cible == "zip":
        with zipfile.ZipFile(sortie) as z:
            assert z.read("a.txt") == b"bonjour" and z.infolist()[0].date_time[0] == 1980
    else:
        with tarfile.open(sortie) as t:
            assert t.extractfile("a.txt").read() == b"bonjour"


def test_tar_avec_liens(tmp_path):
    """Un lien devient une copie ; un lien vers un fichier absent, ou un tube, est laissé."""
    with tarfile.open(tmp_path / "a.tar", "w") as t:
        fichier = tarfile.TarInfo("a.txt")
        fichier.size = 7
        t.addfile(fichier, io.BytesIO(b"bonjour"))
        for nom, genre, vers in (("bon", tarfile.SYMTYPE, "a.txt"), ("casse", tarfile.SYMTYPE, "absent"), ("tube", tarfile.FIFOTYPE, "")):
            i = tarfile.TarInfo(nom)
            i.type, i.linkname = genre, vers
            t.addfile(i)
    archives.convertir_archive(tmp_path / "a.tar", tmp_path / "b.zip", "zip")
    with zipfile.ZipFile(tmp_path / "b.zip") as z:
        assert z.namelist() == ["a.txt", "bon"] and z.read("bon") == b"bonjour"


def test_gzip_abime():
    assert detection._gz(b"\x1f\x8b\x08\0" + b"\xff" * 40, b"") == "gzip"


def test_xml_balise_repetee(tmp_path):
    assert donnees.lire_xml(_ecrire(tmp_path, "a.xml", b"<r><n>1</n><n>2</n><n>3</n></r>")) == {"r": {"n": ["1", "2", "3"]}}


def test_conversion_impossible_ou_vide(tmp_path, monkeypatch):
    source = _ecrire(tmp_path, "a.json", b"[1]")
    with pytest.raises(ERREUR, match="JSON vers MP3"):
        convertir(source, "mp3", tmp_path)
    monkeypatch.setattr(donnees, "convertir_donnees", _rien)
    with pytest.raises(ERREUR, match="aucun fichier"):
        convertir(source, "csv", tmp_path)


def test_modele_attendu_ou_tenu_par_l_antivirus(tmp_path, monkeypatch):
    import mise_a_jour
    from conversion._recuperer_modele import VERROU
    essai = lambda progression: conversion._recuperer_modele(tmp_path / "m.bin", "x", "0", "Raté.", progression)   # noqa: E731
    with VERROU:   # un autre fichier le récupère déjà : la croix marche quand même
        with pytest.raises(ERREUR, match="Retiré"):
            essai(_leve(ERREUR("Retiré de la liste.")))
    monkeypatch.setattr(mise_a_jour, "_telecharger", lambda url, tmp, **o: tmp.write_bytes(b"faux"))
    monkeypatch.setattr(Path, "unlink", _leve(PermissionError("tenu")))
    with pytest.raises(ERREUR, match="Raté"):
        essai(_rien)
    assert not VERROU.locked()   # le prochain essai n'attend pas


def test_disque_sans_liens(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "link", _leve(OSError("clé USB")))
    web._relier(_ecrire(tmp_path, "a", b"contenu"), tmp_path / "b")
    assert (tmp_path / "b").read_bytes() == b"contenu"


# --- routes ------------------------------------------------------------------------------------------------------

@pytest.fixture
def client(monkeypatch):
    with web.creer_app().test_client() as client:
        monkeypatch.setattr(web, "TACHES", {})
        yield client


def _restes():
    return [p.name for p in web.TRAVAIL.iterdir() if p.name != ".verrou"]


def _envoyer(client, adresse, contenu, nom, **champs):
    return client.post(adresse, data={"file": (io.BytesIO(contenu), nom), **champs})


AJOUTS = ["/api/pdf/ajouter", "/api/couper/ajouter", "/api/infos/ajouter", "/api/recevoir"]


@pytest.mark.parametrize("adresse", AJOUTS)
def test_depot_vide_ou_erreur_imprevue(client, monkeypatch, adresse):
    r = client.post(adresse)
    assert r.status_code == 400 and r.json["error"] == "Aucun fichier reçu."
    monkeypatch.setattr(web, "_decrire", _leve(RuntimeError("imprévu")))
    assert _envoyer(client, adresse, b"x", "a.pdf").status_code == 500
    assert not _restes() and not web.TACHES


def test_depots_refuses_sans_rien_laisser(client, monkeypatch):
    photo = io.BytesIO()
    _image().save(photo, "PNG")
    r = _envoyer(client, "/api/infos/ajouter", photo.getvalue(), "propre.png")
    assert r.json == {"id": None, "infos": [], "remarque": ""} and not _restes()   # rien à retirer
    assert _envoyer(client, "/api/infos/ajouter", photo.getvalue()[:60], "abimee.png").status_code == 422 and not _restes()
    monkeypatch.setattr(media, "ffmpeg_exe", lambda: None)
    son = b"RIFF\x24\0\0\0WAVEfmt \x10\0\0\0\1\0\1\0\x40\x1f\0\0\x80\x3e\0\0\2\0\x10\0data\0\0\0\0"
    r = _envoyer(client, "/api/couper/ajouter", son, "a.wav")
    assert r.status_code == 422 and "ffmpeg est introuvable" in r.json["error"] and not _restes()


def test_image_d_un_son_ou_d_un_fichier_retire(client, monkeypatch):
    web.TACHES["son"] = {"status": "recu", "page": "couper", "out": Path("a.mp3")}
    monkeypatch.setattr(allegement, "_vue_video", _leve(ERREUR("pas d'image")))
    assert [client.get(f"/api/couper/image/{i}/1.0").status_code for i in ("son", "absent")] == [404, 404]


@pytest.mark.parametrize("choix", ["{", "[1]", "3"])
def test_pistes_illisibles(client, choix, tmp_path):
    film = tmp_path / "a.mp4"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=64x64:d=1", str(film)], check=True)
    r = _envoyer(client, "/api/convert", film.read_bytes(), "a.mp4", target="mkv", pistes=choix)
    assert r.status_code == 400 and r.json["error"] == "Choix de pistes illisible." and not _restes()


def test_demandes_sur_un_fichier_parti(client, tmp_path):
    for adresse in ("/api/texte/lire", "/api/texte/creer", "/api/sous-titres/creer", "/api/sous-titres/ecouter", "/api/couper/lancer", "/api/infos/retirer"):
        for corps in ({"id": "parti"}, {"id": 3}, [1]):
            assert client.post(adresse, json=corps).status_code == 409, adresse
    assert client.get("/api/sous-titres/lus/x").status_code == client.get("/api/texte/lu/x").status_code == 404
    lu = _ecrire(tmp_path, "l.json", json.dumps([{"texte": "a", "rangees": None}]).encode())
    web.TACHES.update(f={"status": "recu", "page": "pdf", "pages": 1, "name": "a.pdf"}, l={"status": "done", "page": "lecture", "out": lu})
    r = client.post("/api/texte/creer", json={"id": "f", "lu": "l", "textes": [" \n"], "format": "txt"})
    assert r.status_code == 400 and "aucun texte" in r.json["error"]


def test_mot_de_passe_trop_long(client):
    r = client.post("/api/pdf/creer", json={"pages": [{}], "mot_de_passe": "é" * 64})   # 128 octets : la norme en couperait un
    assert r.status_code == 400 and "trop long" in r.json["error"]


def test_langues_illisibles(client, monkeypatch):
    monkeypatch.setattr(lecture, "langues", _leve(ERREUR("Le moteur de lecture de Windows n'a pas répondu.")))
    r = client.get("/api/texte/langues")
    assert r.status_code == 422 and "pas répondu" in r.json["error"]
