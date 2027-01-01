"""Encodage des vidéos selon les Paramètres : codec, copie sans réencodage, qualité, carte graphique et son relais."""
import subprocess

import pytest

import conversion
import parametres
from conversion import media

EXE = media.ffmpeg_exe()
avec_ffmpeg = pytest.mark.skipif(not EXE, reason="ffmpeg absent")


def _regler(monkeypatch, codec="h264", carte=False, qualite="equilibree"):
    valeurs = {**parametres.DEFAUT, "video_codec": codec, "video_carte": carte, "video_qualite": qualite}
    monkeypatch.setattr(parametres, "lire_parametres", lambda: valeurs)
    return valeurs


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """Une seconde de H.264 avec du son et un sous-titre, en MKV."""
    d = tmp_path_factory.mktemp("encodage")
    (d / "st.srt").write_text("1\n00:00:00,000 --> 00:00:00,900\nBonjour\n", encoding="utf-8")
    subprocess.run([EXE, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=1", "-f", "lavfi",
                    "-i", "sine=duration=1", "-i", "st.srt", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "film.mkv"],
                   check=True, cwd=d)
    return d / "film.mkv"


def _codec(chemin):
    return media.pistes(EXE, chemin)[0]["codec"]


def _image(chemin):
    """Empreinte du flux vidéo compressé, sans le conteneur."""
    return subprocess.run([EXE, "-loglevel", "error", "-i", str(chemin), "-map", "0:v:0", "-c", "copy", "-bsf:v",
                           "h264_mp4toannexb", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout


def test_par_defaut_garde_l_original():
    h264 = ["-c:v", "libx264", "-preset", media.PRESET_H264, "-crf", "23", "-pix_fmt", "yuv420p"]
    assert media._essais("h264", "mp4", parametres.DEFAUT) == [["-c:v", "copy"], h264]
    assert media._essais("mpeg4", "mp4", parametres.DEFAUT) == [h264]
    assert media._essais(None, "mp3", parametres.DEFAUT) == media._essais("h264", "gif", parametres.DEFAUT) == [[]]


def test_ordre_des_essais(monkeypatch):
    r = _regler(monkeypatch, "origine", carte=True)
    assert [e[1] for e in media._essais("h264", "mp4", r)] == ["copy", "h264_nvenc", "h264_qsv", "h264_amf", "h264_mf", "libx264"]
    assert [e[1] for e in media._essais("h264", "mp4", r, "subtitles=x")] == ["h264_nvenc", "h264_qsv", "h264_amf", "h264_mf", "libx264"]   # incrusté : pas de copie
    assert [e[1] for e in media._essais("h264", "webm", r)] == ["libvpx-vp9"]   # H.264 interdit en WEBM, pas de VP9 sur la carte
    assert [e[1] for e in media._essais("h264", "mov", _regler(monkeypatch, "av1"))] == ["libx264"]


def test_options_amd(monkeypatch):
    """AMD veut la qualité dans plusieurs options : la même valeur partout, sans {} oublié."""
    essai = media._essais("mpeg4", "mkv", _regler(monkeypatch, "h264", carte=True))[-2]
    q = str(media.AMD["h264"][1]["equilibree"])
    assert essai[1] == "h264_amf" and essai[-6:] == ["-qp_i", q, "-qp_p", q, "-qp_b", q]


def test_encodeur_de_windows_en_nv12(monkeypatch):
    """Media Foundation refuse le yuv420p : rien ne doit le remettre après nv12, même en MP4."""
    essai = media._essais("mpeg4", "mp4", _regler(monkeypatch, "h264", carte=True))[-2]
    assert essai[1] == "h264_mf" and essai.count("-pix_fmt") == 1 and essai[essai.index("-pix_fmt") + 1] == "nv12"
    assert "h264_mf" not in [e[1] for e in media._essais("mpeg4", "mkv", _regler(monkeypatch, "h264", carte=True))]   # le MKV échouerait


def test_pilote_nvidia_trop_ancien(monkeypatch):
    """Aucun codec à cause du pilote : la page le dit ; si un autre encodeur marche, rien à signaler."""
    from web import creer_app
    erreur = b"[h264_nvenc] Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0"
    monkeypatch.setattr(media, "ffmpeg_exe", lambda: "ffmpeg")
    monkeypatch.setattr(media.pilote_ancien.__globals__["subprocess"], "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, b"", erreur))
    client = creer_app().test_client()
    for codecs, ancien in (([], True), (["h264"], False)):
        monkeypatch.setattr(media, "codecs_carte", lambda: codecs)
        assert client.get("/api/encodeurs").json == {"carte": codecs, "pilote_ancien": ancien}
    erreur = b"[h264_nvenc] Cannot load nvcuda.dll"   # pas de carte NVIDIA
    assert not media.pilote_ancien()


def test_chaque_niveau_existe_partout():
    for encodeurs in (media.PROCESSEUR, *media.CARTES):
        for _, niveaux in encodeurs.values():
            assert tuple(niveaux) == parametres.CHOIX["video_qualite"]
            assert sorted(niveaux.values(), reverse=encodeurs is not media.WINDOWS) == list(niveaux.values())   # plus haut : moins compressé, sauf pour Windows


@avec_ffmpeg
@pytest.mark.parametrize("codec,cible,attendu", [("h265", "mp4", "hevc"), ("h265", "mov", "hevc"), ("av1", "mp4", "av1"),
                                                 ("av1", "webm", "av1"), ("h264", "webm", "vp9")])
def test_codec_choisi(film, tmp_path, monkeypatch, codec, cible, attendu):
    _regler(monkeypatch, codec)
    assert _codec(conversion.convertir(film, cible, tmp_path)) == attendu


@avec_ffmpeg
def test_garder_l_original(film, tmp_path, monkeypatch):
    """Copie : exactement la même image compressée. Avec un sous-titre incrusté, l'image est forcément réencodée."""
    _regler(monkeypatch, "origine")
    assert _image(conversion.convertir(film, "mp4", tmp_path)) == _image(film)
    incruste = conversion.convertir(film, "mov", tmp_path, pistes={"audio": [1], "sous_titres": [], "incruster": 2})
    assert _codec(incruste) == "h264" and _image(incruste) != _image(film)


@avec_ffmpeg
def test_h264_10_bits_reencode_en_mp4(film, tmp_path, monkeypatch):
    """Un H.264 en 10 bits, illisible sur presque tous les appareils, n'est pas copié en MP4."""
    _regler(monkeypatch, "origine")
    subprocess.run([EXE, "-loglevel", "error", "-i", str(film), "-c:v", "libx264", "-pix_fmt", "yuv420p10le", "dix.mkv"],
                   check=True, cwd=tmp_path)
    assert media.pistes(EXE, tmp_path / "dix.mkv")[0]["pixels"] == "yuv420p10le"
    assert media.pistes(EXE, conversion.convertir(tmp_path / "dix.mkv", "mp4", tmp_path))[0]["pixels"] == "yuv420p"


@avec_ffmpeg
def test_le_processeur_prend_le_relais(film, tmp_path, monkeypatch):
    """La carte graphique refuse (absente, pilote, image trop petite) : la conversion aboutit quand même."""
    _regler(monkeypatch, "h265", carte=True)
    for carte in media.CARTES:
        monkeypatch.setitem(carte, "h265", (["-c:v", "encodeur_absent", "-cq", "{}"], carte["h265"][1]))
    assert _codec(conversion.convertir(film, "mp4", tmp_path)) == "hevc"


@avec_ffmpeg
def test_fichier_abime_message_clair(tmp_path, monkeypatch):
    _regler(monkeypatch, "origine", carte=True)
    (tmp_path / "x.mkv").write_bytes(b"\x1a\x45\xdf\xa3" + b"0" * 500)
    with pytest.raises(conversion.ErreurConversion):
        conversion.convertir(tmp_path / "x.mkv", "mp4", tmp_path)
    assert not (tmp_path / "x.mp4").exists()


@avec_ffmpeg
@pytest.mark.parametrize("cible", ["mp4", "mov"])
def test_encodeur_de_windows_de_ce_pc(film, tmp_path, monkeypatch, cible):
    """Sur un PC dont la puce est connue de Windows, l'encodeur de Windows seul donne un vrai fichier."""
    monkeypatch.setattr(media, "CARTES", [media.WINDOWS])
    codecs = media.codecs_carte.__wrapped__()
    if not codecs:
        pytest.skip("pas d'encodeur matériel dans Windows")
    monkeypatch.setattr(media, "PROCESSEUR", {})
    for codec in codecs:
        _regler(monkeypatch, codec, carte=True)
        sortie = conversion.convertir(film, cible, tmp_path)
        assert _codec(sortie) == {"h265": "hevc"}.get(codec, codec) and media.duree(EXE, sortie) == pytest.approx(media.duree(EXE, film), abs=0.2)


@avec_ffmpeg
def test_carte_graphique_de_ce_pc(film, tmp_path, monkeypatch):
    """Sur un PC avec une carte ou une puce compatible, chaque codec annoncé donne un vrai fichier, sans le relais du processeur."""
    codecs = media.codecs_carte()
    if not codecs:
        pytest.skip("pas de carte ni de puce compatible")
    monkeypatch.setattr(media, "PROCESSEUR", {})
    for codec in codecs:
        _regler(monkeypatch, codec, carte=True)
        assert _codec(conversion.convertir(film, "mp4", tmp_path)) == {"h265": "hevc"}.get(codec, codec)


@avec_ffmpeg
@pytest.mark.parametrize("cible", ["mp4", "mov", "mkv", "avi", "webm", "gif"])
def test_taille_impaire(monkeypatch, tmp_path, cible):
    """Capture d'écran en 101 x 75 : H.264 et H.265 refusent une taille impaire, le dernier pixel est coupé."""
    _regler(monkeypatch, "h265" if cible == "mov" else "h264")
    subprocess.run([EXE, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=101x75:rate=10:duration=1", "-c:v", "libvpx-vp9",
                    "-pix_fmt", "yuv420p", "capture.webm" if cible != "webm" else "capture.mkv"], check=True, cwd=tmp_path)
    source = next(tmp_path.glob("capture.*"))
    assert media.pistes(EXE, source)[0]["largeur"] == 101
    piste = media.pistes(EXE, conversion.convertir(source, cible, tmp_path))[0]
    assert (piste["largeur"], piste["hauteur"]) == ((100, 74) if cible in ("mp4", "mov", "mkv") else (101, 75))


@avec_ffmpeg
@pytest.mark.parametrize("disposition, canaux", [("5.1(side)", 6), ("5.0(side)", 5), ("quad", 4), ("7.1", 8), ("mono", 1)])
def test_son_de_film_en_webm(tmp_path, disposition, canaux):
    """Opus refuse 5.1(side), la disposition des sons AC3 : ramenée à 5.1. Aucun canal perdu ni ajouté."""
    subprocess.run([EXE, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=64x48:rate=10:duration=1", "-f", "lavfi", "-i",
                    f"anullsrc=channel_layout={disposition}:sample_rate=48000", "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "ac3" if "side" in disposition else "flac", "film.mkv"], check=True, cwd=tmp_path)
    son = media.pistes(EXE, conversion.convertir(tmp_path / "film.mkv", "webm", tmp_path))[1]
    assert (son["codec"], son["canaux"]) == ("opus", canaux)
