"""Pistes d'une vidéo : lecture, meilleure qualité, conversion selon les choix (fichiers fabriqués par ffmpeg)."""
import subprocess

import pytest

from conversion import media

EXE = media.ffmpeg_exe()
pytestmark = pytest.mark.skipif(not EXE, reason="ffmpeg absent")


def _ffmpeg(*args, cwd=None):
    subprocess.run([EXE, "-hide_banner", "-loglevel", "error", "-y", *args], check=True, cwd=cwd)


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """Film MKV : 2 vidéos (720p et 360p), 2 audios (stéréo FR, 5.1 EN par défaut), sous-titres texte FR et EN.
    (ffmpeg ne sait pas fabriquer un sous-titre dessiné à partir de texte : ce cas est essayé à part.)"""
    d = tmp_path_factory.mktemp("film")
    (d / "fr.srt").write_text("1\n00:00:00,000 --> 00:00:01,800\nBonjour à tous\n", encoding="utf-8")
    (d / "en.srt").write_text("1\n00:00:00,000 --> 00:00:01,800\nHello everyone\n", encoding="utf-8")
    _ffmpeg("-f", "lavfi", "-i", "color=c=blue:size=1280x720:rate=25:duration=2",
            "-f", "lavfi", "-i", "color=c=gray:size=640x360:rate=25:duration=2",
            "-f", "lavfi", "-i", "sine=f=440:duration=2", "-f", "lavfi", "-i", "sine=f=880:duration=2",
            "-i", "fr.srt", "-i", "en.srt",
            "-map", "0", "-map", "1", "-map", "2", "-map", "3", "-map", "4", "-map", "5",
            "-c:v", "libx264", "-preset", "ultrafast", "-c:a:0", "aac", "-ac:a:0", "2", "-c:a:1", "ac3", "-ac:a:1", "6",
            "-c:s", "srt",
            "-metadata:s:a:0", "language=fre", "-metadata:s:a:1", "language=eng", "-metadata:s:a:1", "title=VO 5.1",
            "-metadata:s:s:0", "language=fre", "-metadata:s:s:1", "language=eng",
            "-disposition:a:0", "0", "-disposition:a:1", "default", "film.mkv", cwd=d)
    return d / "film.mkv"


def test_lecture_des_pistes(film):
    p = media.pistes(EXE, film)
    assert [x["genre"] for x in p] == ["video", "video", "audio", "audio", "sous_titre", "sous_titre"]
    assert (p[0]["largeur"], p[0]["hauteur"], p[0]["ips"]) == (1280, 720, 25.0)
    assert (p[2]["langue"], p[2]["canaux"], p[2]["defaut"]) == ("fre", 2, False)
    assert (p[3]["langue"], p[3]["canaux"], p[3]["defaut"], p[3]["titre"]) == ("eng", 6, True, "VO 5.1")
    assert [x["image"] for x in p[4:]] == [False, False]


def test_meilleure_qualite(film):
    p = media.pistes(EXE, film)
    assert media._meilleure(p, "video") == 0 and media._meilleure(p, "audio") == 3   # 720p ; 5.1 avant stéréo
    assert media._meilleure([], "audio") is None


def test_pistes_d_un_mp4_index_a_la_fin(tmp_path):
    """Index (moov) à la fin, sans faststart : le fichier entier est lu, les pistes sont trouvées."""
    _ffmpeg("-f", "lavfi", "-i", "color=size=320x240:duration=1", "-f", "lavfi", "-i", "sine=duration=1",
            "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "film.mp4", cwd=tmp_path)
    assert [x["genre"] for x in media.pistes(EXE, tmp_path / "film.mp4")] == ["video", "audio"]


ENTETE_BLURAY = """Input #0, matroska,webm, from 'film.mkv':
  Duration: 02:10:00.00, start: 0.000000, bitrate: 25000 kb/s
  Stream #0:0(eng): Video: hevc (Main 10), yuv420p10le(tv), 3840x2160 [SAR 1:1 DAR 16:9], 23.98 fps, 23.98 tbr, 1k tbn (default)
  Stream #0:1(eng): Audio: truehd, 48000 Hz, 7.1, s32 (default)
    Metadata:
      title           : TrueHD Atmos 7.1
  Stream #0:2(fre): Audio: eac3, 48000 Hz, 5.1(side), fltp
    Metadata:
      BPS             : 640000
  Stream #0:3(fre): Subtitle: hdmv_pgs_subtitle (forced)
  Stream #0:4: Video: mjpeg (Baseline), yuvj420p, 600x900, 90k tbr, 90k tbn (attached pic)
"""


def test_entete_bluray(monkeypatch):
    """Sous-titre dessiné (PGS), forcé ; débit lu dans le tag BPS ; pochette ignorée ; TrueHD 7.1 meilleure."""
    class Fini:
        stderr = ENTETE_BLURAY
    monkeypatch.setattr(media.pistes.__globals__["subprocess"], "run", lambda *a, **k: Fini())
    p = media.pistes("ffmpeg", "film.mkv")
    assert [x["index"] for x in p] == [0, 1, 2, 3]
    assert (p[0]["largeur"], p[0]["ips"]) == (3840, 23.98) and p[1]["canaux"] == 8 and p[1]["titre"] == "TrueHD Atmos 7.1"
    assert (p[2]["canaux"], p[2]["debit"]) == (6, 640) and p[3]["image"] and p[3]["forcee"]
    assert media._meilleure(p, "audio") == 1


def _genres(chemin):
    return [(p["genre"], p.get("langue")) for p in media.pistes(EXE, chemin)]


def test_par_defaut_garde_les_sous_titres(film, tmp_path):
    """Sans choix : meilleure vidéo, l'audio « par défaut » (EN 5.1), et les sous-titres texte en pistes (MP4)."""
    from conversion import convertir
    sortie = convertir(film, "mp4", tmp_path)
    assert _genres(sortie) == [("video", None), ("audio", "eng"), ("sous_titre", "fre"), ("sous_titre", "eng")]
    assert media.pistes(EXE, sortie)[0]["largeur"] == 1280


def test_pistes_choisies(film, tmp_path):
    """Vidéo 360p, deux audios dans l'ordre choisi (le FR devient la piste par défaut), un seul sous-titre."""
    from conversion import convertir
    choix = {"video": 1, "audio": [2, 3], "sous_titres": [5], "incruster": None}
    sortie = convertir(film, "mov", tmp_path, pistes=choix)   # MKV vers MKV : rien à convertir, donc MOV
    p = media.pistes(EXE, sortie)
    assert _genres(sortie) == [("video", None), ("audio", "fra"), ("audio", "eng"), ("sous_titre", "eng")]   # fre -> fra (MOV)
    assert p[0]["largeur"] == 640 and p[1]["defaut"] and not p[2]["defaut"]


def test_incrustation(film, tmp_path):
    """Sous-titre FR dessiné dans l'image : l'image change en bas, là où passe le texte."""
    from PIL import Image

    from conversion import convertir
    avec = convertir(film, "mp4", tmp_path, pistes={"audio": [3], "sous_titres": [], "incruster": 4})
    sans = convertir(film, "mp4", tmp_path / "sans" if (tmp_path / "sans").mkdir() is None else None,
                     pistes={"audio": [3], "sous_titres": []})
    images = []
    for f in (avec, sans):
        _ffmpeg("-ss", "0.5", "-i", str(f), "-frames:v", "1", str(f.with_suffix(".png")))
        images.append(Image.open(f.with_suffix(".png")).convert("L").crop((0, 600, 1280, 720)))
    assert images[0].getextrema() != images[1].getextrema()   # du texte clair sur le fond uni
    assert [g for g, _ in _genres(avec)] == ["video", "audio"]


@pytest.mark.parametrize("cible,choix,message", [
    ("avi", {"audio": [2, 3]}, "Une seule piste audio"),
    ("avi", {"sous_titres": [4]}, "ne garde pas de sous-titres"),
    ("gif", {"audio": [2]}, "pas de son"),
    ("mp4", {"audio": [99]}, "introuvable"),
    ("mp4", {"video": 2}, "introuvable"),
])
def test_choix_impossibles(film, tmp_path, cible, choix, message):
    from conversion import ErreurConversion, convertir
    with pytest.raises(ErreurConversion, match=message):
        convertir(film, cible, tmp_path, pistes=choix)


def test_son_seul_de_la_piste_choisie(film, tmp_path):
    from conversion import convertir
    sortie = convertir(film, "mp3", tmp_path, pistes={"audio": [2]})
    assert [p["canaux"] for p in media.pistes(EXE, sortie)] == [2]   # la piste FR stéréo, pas la 5.1


def test_sous_titre_dessine_garde_seulement_en_mkv():
    p = [{"index": 0, "genre": "video", "largeur": 1, "hauteur": 1, "ips": 1, "debit": None},
         {"index": 1, "genre": "sous_titre", "image": True, "forcee": False, "codec": "hdmv_pgs_subtitle"}]
    from conversion import ErreurConversion
    assert media._possible(p, "mkv")["sous_titres"] == [1] and media._possible(p, "mp4")["sous_titres"] == []
    with pytest.raises(ErreurConversion, match="qu'en MKV"):
        media._carte(p, {"sous_titres": [1]}, "mp4", "film.mkv")
    with pytest.raises(ErreurConversion, match="pas encore être incrusté"):
        media._carte(p, {"incruster": 1}, "mp4", "film.mkv")


@pytest.mark.parametrize("cible,choix", [("gif", None), ("gif", {"incruster": 4}), ("avi", {"audio": [2], "incruster": 5})])
def test_gif_et_avi(film, tmp_path, cible, choix):
    """Le GIF a son propre graphe de filtres (palette) : l'incrustation passe devant ; l'AVI n'a qu'une piste audio."""
    from conversion import convertir
    sortie = convertir(film, cible, tmp_path, pistes=choix)
    assert [p["genre"] for p in media.pistes(EXE, sortie)] == (["video"] if cible == "gif" else ["video", "audio"])


def test_son_seul_sans_piste_video(tmp_path):
    """Un fichier audio ordinaire passe toujours : aucune piste vidéo n'est exigée pour une sortie son."""
    import formats

    from conversion import convertir
    assert all(media._possible([], c)["video"] is False for c in formats.SORTIES["audio"])
    _ffmpeg("-f", "lavfi", "-i", "sine=duration=0.5", "son.mp3", cwd=tmp_path)
    assert [p["genre"] for p in media.pistes(EXE, convertir(tmp_path / "son.mp3", "wav", tmp_path))] == ["audio"]
def test_recevoir_puis_convertir_avec_choix(film):
    """La vidéo est reçue au dépôt (pistes lues), puis convertie sans être renvoyée, avec les pistes choisies."""
    import io
    import json
    import time

    import web
    client = web.creer_app().test_client()
    local = "http://127.0.0.1:47815"
    r = client.post("/api/recevoir", data={"file": (io.BytesIO(film.read_bytes()), "Mon film.mkv")}, base_url=local)
    assert r.status_code == 200, r.json
    d = r.json
    assert d["meilleure"] == {"video": 0, "audio": 3} and len(d["pistes"]) == 6
    assert d["cibles"]["mp4"]["defaut"] == {"video": 0, "audio": [3], "sous_titres": [4, 5], "incruster": None}
    assert d["cibles"]["avi"]["possible"]["audio_max"] == 1 and d["cibles"]["mp3"]["possible"]["video"] is False   # son seul : on choisit la piste audio
    assert all(t["id"] != d["id"] for t in client.get("/api/jobs", base_url=local).json)   # rien à reprendre
    jid = client.post("/api/convert", data={"job": d["id"], "target": "mp4",
                                            "pistes": json.dumps({"video": 1, "audio": [2], "sous_titres": [4]})},
                      base_url=local).json["id"]
    for _ in range(400):
        if web.TACHES[jid]["status"] != "working":
            break
        time.sleep(0.05)
    t = web.TACHES[jid]
    assert t["status"] == "done", t.get("error")
    assert [(p["genre"], p.get("langue")) for p in media.pistes(EXE, t["out"])] == [("video", None), ("audio", "fre"), ("sous_titre", "fre")]
    assert (web.TRAVAIL / d["id"]).is_dir()   # le fichier reçu reste pour une autre conversion


def test_recevoir_refuse_ce_qui_n_est_pas_une_video():
    import io

    import web
    r = web.creer_app().test_client().post("/api/recevoir", data={"file": (io.BytesIO(b"a,b\n1,2\n"), "t.csv")},
                                           base_url="http://127.0.0.1:47815")
    assert r.status_code == 422
