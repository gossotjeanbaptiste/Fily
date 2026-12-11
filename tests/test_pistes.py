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
