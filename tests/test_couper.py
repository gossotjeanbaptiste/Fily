"""Page Couper : garder un passage d'une vidéo ou d'un son."""
import io
import subprocess
import time

import pytest

import conversion
import web
from conversion import media

EXE = media.ffmpeg_exe()
# une image complète toutes les 5 secondes : la coupe rapide ne peut commencer que là
FILM = ["-f", "lavfi", "-i", "testsrc2=s=160x120:r=10:d=12", "-f", "lavfi", "-i", "sine=440:d=12", "-g", "50", "-sc_threshold", "0"]
SON = ["-f", "lavfi", "-i", "aevalsrc='if(lt(t,6),0.05,0.8)*sin(2764*t)':d=12"]   # faible jusqu'à 6 s, fort ensuite


def _fabriquer(chemin, options):
    subprocess.run([EXE, "-y", "-loglevel", "error", *options, str(chemin)], check=True)
    return chemin


def _couper(source, tmp_path, debut, fin, precis=True):
    dossier = tmp_path / "sortie"
    dossier.mkdir(exist_ok=True)
    return media.couper_media(source, dossier, lambda p: None, debut, fin, precis)


def _duree(chemin):
    """Durée réelle, en décodant : l'en-tête peut mentir."""
    r = subprocess.run([EXE, "-hide_banner", "-i", str(chemin), "-f", "null", "-"], capture_output=True, text=True)
    assert "rror" not in r.stderr, r.stderr
    h, m, s = r.stderr.rsplit("time=", 1)[1].split()[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _codecs(chemin):
    return [(p["genre"], p["codec"]) for p in media.pistes(EXE, chemin)]


@pytest.mark.parametrize("ext, attendu", [("mp4", "mp4"), ("mkv", "mkv"), ("webm", "webm"), ("avi", "avi"), ("mov", "mov"), ("flv", "mp4"), ("wmv", "mp4")])
def test_video_precise(tmp_path, ext, attendu):
    sortie = _couper(_fabriquer(tmp_path / f"f.{ext}", FILM), tmp_path, 3.2, 7.4)
    assert sortie.suffix == f".{attendu}" and _duree(sortie) == pytest.approx(4.2, abs=0.25)
    assert [g for g, _ in _codecs(sortie)] == ["video", "audio"]


def test_video_precise_commence_a_la_bonne_image(tmp_path):
    from conversion import allegement
    source = _fabriquer(tmp_path / "f.mp4", FILM)
    sortie = _couper(source, tmp_path, 3.2, 7.4)
    from PIL import ImageChops, ImageStat
    ecart = lambda a, b: sum(ImageStat.Stat(ImageChops.difference(a, b)).mean)   # noqa: E731
    vue = lambda f, t: allegement._vue_video(EXE, f, t)   # noqa: E731
    assert ecart(vue(sortie, 0), vue(source, 3.2)) < 12 < ecart(vue(sortie, 0), vue(source, 0))


@pytest.mark.parametrize("ext", ["mp4", "mkv", "webm", "avi", "mov", "flv", "wmv", "m4v", "ogv"])
def test_video_rapide_garde_tout_et_commence_un_peu_avant(tmp_path, ext):
    options = [*FILM, "-f", "ogg", "-c:v", "libtheora", "-c:a", "libvorbis"] if ext == "ogv" else FILM
    source = _fabriquer(tmp_path / f"f.{ext}", options)
    sortie = _couper(source, tmp_path, 7, 10, precis=False)
    assert sortie.suffix == f".{ext}" and sorted(_codecs(sortie)) == sorted(_codecs(source)) and 2.9 <= _duree(sortie) <= 8.1


@pytest.mark.parametrize("ext", ["mp3", "wav", "flac", "ogg", "m4a", "aac", "opus", "wma"])
def test_son_coupe_juste_sans_reencodage(tmp_path, ext):
    source = _fabriquer(tmp_path / f"s.{ext}", SON)
    sortie = _couper(source, tmp_path, 5, 8)
    assert sortie.suffix == f".{ext}" and _codecs(sortie) == _codecs(source) and _duree(sortie) == pytest.approx(3, abs=0.2)
    # la première seconde du passage est faible, la suite forte : il commence bien à 5 s
    def volume(debut, duree):
        r = subprocess.run([EXE, "-i", str(sortie), "-af", f"atrim={debut}:{debut + duree},volumedetect", "-f", "null", "-"], capture_output=True, text=True)
        return float(r.stderr.split("mean_volume:")[1].split()[0])
    assert volume(0.1, 0.7) < volume(1.3, 0.7) - 15


@pytest.mark.parametrize("ext", ["mp3", "flac", "m4a"])
def test_pochette_et_titre_gardes(tmp_path, ext):
    son = _fabriquer(tmp_path / f"s.{ext}", [*SON, "-metadata", "title=Été"])
    _fabriquer(tmp_path / "p.png", ["-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1"])
    source = _fabriquer(tmp_path / f"avec.{ext}", ["-i", str(son), "-i", str(tmp_path / "p.png"), "-map", "0", "-map", "1", "-c", "copy", "-disposition:v", "attached_pic"])
    sortie = _couper(source, tmp_path, 4, 6)
    entete = media._entete(EXE, sortie)
    assert _duree(sortie) == pytest.approx(2, abs=0.2) and "attached pic" in entete and "Été" in entete


def test_toutes_les_langues_gardees(tmp_path):
    deux = [*FILM, "-map", "0", "-map", "1", "-map", "1", "-metadata:s:a:0", "language=fre", "-metadata:s:a:1", "language=eng"]
    source = _fabriquer(tmp_path / "f.mkv", deux)
    for precis in (True, False):
        assert [p["langue"] for p in media.pistes(EXE, _couper(source, tmp_path, 1, 3, precis))] [1:] == ["fre", "eng"]


def test_mp4_qui_ne_contient_que_du_son(tmp_path):
    source = _fabriquer(tmp_path / "f.mp4", [*SON, "-c:a", "aac"])
    assert _duree(_couper(source, tmp_path, 2, 4)) == pytest.approx(2, abs=0.2)


def test_croix(tmp_path):
    def retiree(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        media.couper_media(_fabriquer(tmp_path / "f.mp4", FILM), tmp_path, retiree, 0, 10, True)


@pytest.fixture
def client(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _ajouter(client, chemin, nom=None):
    return client.post("/api/couper/ajouter", data={"file": (io.BytesIO(chemin.read_bytes()), nom or chemin.name)})


def test_par_le_serveur(client, tmp_path):
    recu = _ajouter(client, _fabriquer(tmp_path / "f.mp4", FILM), "Vidéo d'été.mp4").json
    assert recu["duree"] == pytest.approx(12, abs=0.1) and recu["definition"] == [160, 120]
    assert client.get(f"/api/couper/image/{recu['id']}/3.5").data.startswith(b"\xff\xd8")
    jid = client.post("/api/couper/lancer", json={"id": recu["id"], "debut": 2, "fin": 4.5, "precis": True}).json["id"]
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{jid}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done" and tache["name"] == "Vidéo d'été-coupe.mp4", tache
    assert len(client.get(f"/api/download/{jid}").data) == tache["size"]
    assert web.TACHES[recu["id"]]["out"].exists()   # un autre passage peut suivre


def test_son_sans_image_et_refus(client, tmp_path):
    recu = _ajouter(client, _fabriquer(tmp_path / "s.mp3", SON)).json
    assert recu["definition"] is None and client.get(f"/api/couper/image/{recu['id']}/1.0").status_code == 404
    (tmp_path / "n.txt").write_text("bonjour")
    r = _ajouter(client, tmp_path / "n.txt")
    assert r.status_code == 422 and "vidéo ou un son" in r.json["error"]
    lancer = lambda **c: client.post("/api/couper/lancer", json={"id": recu["id"], "debut": 1, "fin": 2, **c}).status_code   # noqa: E731
    assert lancer(id="x") == 409
    for change in ({"debut": -1}, {"debut": 2}, {"fin": 50}, {"fin": "2"}, {"debut": True}, {"precis": 1}, {"fin": None}, {"fin": float("nan")}):
        assert lancer(**change) == 400, change


# --- assembler ---------------------------------------------------------------------------------------------------
def _couleur(couleur, taille="160x120", duree=2, ips=10, son=440):
    return ["-f", "lavfi", "-i", f"color={couleur}:s={taille}:r={ips}:d={duree}", *(["-f", "lavfi", "-i", f"sine={son}:d={duree}"] if son else [])]


def _clip(source, debut=0, fin=2, tour=0, place=0.5):
    return {"source": source, "debut": debut, "fin": fin, "tour": tour, "place": place}


def _assembler(tmp_path, *clips, cadrage="origine", son="garder"):
    dossier = tmp_path / "sortie"
    dossier.mkdir(exist_ok=True)
    return media.assembler_media(dossier, lambda p: None, list(clips), cadrage, son)


def _pixel(chemin, instant, x, y):
    """Couleur dominante (R, V, B, ou N pour noir) à cet endroit de l'image, en parts de sa taille."""
    from conversion import allegement
    im = allegement._vue_video(EXE, chemin, instant)
    p = im.getpixel((int(x * im.width), int(y * im.height)))
    return "N" if max(p) < 60 else "RVB"[p.index(max(p))]


def _volume(chemin, debut, duree):
    r = subprocess.run([EXE, "-i", str(chemin), "-af", f"atrim={debut}:{debut + duree},volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    return float(r.stderr.split("mean_volume:")[1].split()[0])


def test_assembler_des_videos_differentes(tmp_path):
    """Formats, tailles, rythmes et sons différents, dont une muette : l'ordre, les durées et les proportions sont bons."""
    a = _fabriquer(tmp_path / "a.mp4", _couleur("red"))
    b = _fabriquer(tmp_path / "b.webm", _couleur("blue", "120x240", ips=25, son=None))
    c = _fabriquer(tmp_path / "c.avi", [*_couleur("lime", "320x240"), "-ac", "1", "-ar", "22050"])
    sortie = _assembler(tmp_path, _clip(a, 0.5, 1.5), _clip(b), _clip(c, 0, 1))
    piste = media.pistes(EXE, sortie)[0]
    assert _duree(sortie) == pytest.approx(4, abs=0.15) and _codecs(sortie) == [("video", "h264"), ("audio", "aac")]
    assert (piste["largeur"], piste["hauteur"], piste["ips"]) == (320, 240, 25)
    assert [_pixel(sortie, t, .5, .5) for t in (.5, 2, 3.5)] == ["R", "B", "V"] and _pixel(sortie, 2, .05, .5) == "N"   # la vidéo haute a ses bandes noires
    assert _volume(sortie, 1.2, 1.5) < -80 < -40 < _volume(sortie, 3.2, .6)


@pytest.mark.parametrize("cadrage, place, tour, taille, couleurs", [
    ("vertical", 0, 0, (136, 240), "RR"), ("vertical", 1, 0, (136, 240), "BB"), ("carre", .5, 0, (240, 240), "RB"),
    ("origine", .5, 90, (240, 480), "RR"), ("carre", 0, 90, (240, 240), "RR"), ("carre", 0, 270, (240, 240), "BB"), ("origine", .5, 180, (480, 240), "BR")])
def test_cadrer_et_tourner(tmp_path, cadrage, place, tour, taille, couleurs):
    """480 × 240, rouge à gauche et bleu à droite ; couleurs : en haut à gauche et en haut à droite du résultat."""
    source = _fabriquer(tmp_path / "f.mp4", ["-f", "lavfi", "-i", "color=red:s=240x240:d=1:r=10", "-f", "lavfi", "-i", "color=blue:s=240x240:d=1:r=10", "-filter_complex", "hstack"])
    sortie = _assembler(tmp_path, _clip(source, 0, 1, tour, place), cadrage=cadrage)
    piste = media.pistes(EXE, sortie)[0]
    assert (piste["largeur"], piste["hauteur"]) == taille
    assert _pixel(sortie, 0, .1, .1) + _pixel(sortie, 0, .9, .1) == couleurs


def test_video_de_telephone_couchee_avec_une_note(tmp_path):
    """Enregistrée en 480 × 240 avec la note « à tourner » : vue debout, elle doit le rester."""
    couchee = _fabriquer(tmp_path / "c.mp4", _couleur("red", "480x240"))
    source = _fabriquer(tmp_path / "f.mp4", ["-display_rotation", "-90", "-i", str(couchee), "-c", "copy"])
    entete = media._entete(EXE, source)
    assert media._taille_affichee(entete, media.pistes(EXE, source, entete)[0]) == (240, 480)
    sortie = _assembler(tmp_path, _clip(source, 0, 1))
    piste = media.pistes(EXE, sortie)[0]
    assert (piste["largeur"], piste["hauteur"]) == (240, 480) and _pixel(sortie, 0, .05, .05) == "R" == _pixel(sortie, 0, .5, .95)


def test_pixels_qui_ne_sont_pas_carres(tmp_path):
    source = _fabriquer(tmp_path / "dvd.mpg", [*_couleur("red", "720x576", ips=25), "-aspect", "16:9", "-c:v", "mpeg2video"])
    piste = media.pistes(EXE, _assembler(tmp_path, _clip(source, 0, 1)))[0]
    assert (piste["largeur"], piste["hauteur"]) == (1024, 576)


def test_une_video_haute_apres_une_large_ne_gonfle_pas_l_image(tmp_path):
    a, b = _fabriquer(tmp_path / "a.mp4", _couleur("red", "320x180")), _fabriquer(tmp_path / "b.mp4", _couleur("blue", "180x320"))
    piste = media.pistes(EXE, _assembler(tmp_path, _clip(a, 0, .5), _clip(b, 0, .5)))[0]
    assert (piste["largeur"], piste["hauteur"]) == (320, 180)


def test_son_au_meme_niveau_ou_retire(tmp_path):
    faible = _fabriquer(tmp_path / "a.mp4", [*_couleur("red", duree=6), "-af", "volume=-24dB"])
    fort = _fabriquer(tmp_path / "b.mp4", [*_couleur("blue", duree=6), "-af", "volume=15dB"])
    clips = _clip(faible, 0, 6), _clip(fort, 0, 6)
    ecart = lambda s: abs(_volume(s, 3, 2) - _volume(s, 9, 2))   # noqa: E731
    assert ecart(_assembler(tmp_path, *clips)) > 25 and ecart(_assembler(tmp_path, *clips, son="normal")) < 4
    assert _codecs(_assembler(tmp_path, *clips, son="retirer")) == [("video", "h264")]


def test_assembler_echecs(tmp_path, monkeypatch):
    film, son = _fabriquer(tmp_path / "f.mp4", _couleur("red")), _fabriquer(tmp_path / "s.mp3", SON)
    with pytest.raises(conversion.ErreurConversion, match="pas d'image"):
        _assembler(tmp_path, _clip(film), _clip(son))
    monkeypatch.setattr(media, "_lancer", lambda *a: "No space left on device")
    with pytest.raises(conversion.ErreurConversion, match="disque"):
        _assembler(tmp_path, _clip(film))
    monkeypatch.setattr(media, "ffmpeg_exe", lambda: None)
    with pytest.raises(conversion.ErreurConversion, match="introuvable"):
        _assembler(tmp_path, _clip(film))


def test_assembler_par_le_serveur(client, tmp_path):
    ids = [_ajouter(client, _fabriquer(tmp_path / f"{n}.mp4", _couleur(c))).json["id"] for n, c in (("mer", "blue"), ("feu", "red"))]
    demande = {"clips": [{"id": i, "debut": 0, "fin": 1, "tour": 0, "place": .5} for i in ids], "cadrage": "carre", "son": "garder"}
    r = client.post("/api/couper/assembler", json=demande)
    for i in ids:
        client.delete(f"/api/job/{i}")   # retirées de la page : le travail continue
    fin = time.time() + 60
    while (tache := client.get(f"/api/job/{r.json['id']}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done" and tache["name"] == "mer-assemble.mp4" and client.get(f"/api/download/{r.json['id']}").data[4:8] == b"ftyp"
    assert client.post("/api/couper/assembler", json=demande).status_code == 409
    clip = demande["clips"][0] = {**demande["clips"][0], "id": _ajouter(client, tmp_path / "mer.mp4").json["id"]}
    for mauvais in ({"tour": 45}, {"tour": True}, {"place": 2}, {"place": "0"}, {"fin": 0}, {"fin": 99}, {"debut": None}):
        assert client.post("/api/couper/assembler", json={**demande, "clips": [{**clip, **mauvais}]}).status_code == 400, mauvais
    for mauvais in ({"clips": []}, {"clips": None}, {"cadrage": "rond"}, {"cadrage": []}, {"son": "fort"}, {"son": {}}):
        assert client.post("/api/couper/assembler", json={**demande, **mauvais}).status_code == 400, mauvais
    assert client.post("/api/couper/assembler", json={**demande, "clips": [3]}).status_code == 409
