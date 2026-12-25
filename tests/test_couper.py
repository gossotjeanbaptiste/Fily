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
