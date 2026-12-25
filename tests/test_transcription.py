"""Page Sous-titres : écoute (whisper imité, sauf pour le lancement), écriture des fichiers et routes."""
import io
import json
import subprocess
import sys
import time

import pytest

import conversion
import web
from conversion import media, transcription

LIGNES = [{"debut": 0, "fin": 1.5, "texte": "Bonjour <à tous>"}, {"debut": 1.5, "fin": 3661.25, "texte": "Il faut compter environ trois semaines pour une armoire ancienne"}]


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    chemin = tmp_path_factory.mktemp("films") / "film.mp4"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=64x64:d=3", "-f", "lavfi", "-i", "sine=d=3",
                    "-shortest", str(chemin)], check=True)
    return chemin


def test_ecriture_srt_vtt_txt():
    srt = transcription._ecrire(LIGNES, "srt")
    assert srt.startswith("1\n00:00:00,000 --> 00:00:01,500\nBonjour <à tous>\n\n2\n00:00:01,500 --> 01:01:01,250\n")
    assert "Il faut compter environ trois\nsemaines pour une armoire ancienne" in srt
    vtt = transcription._ecrire(LIGNES, "vtt")
    assert vtt.startswith("WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nBonjour &lt;à tous&gt;")
    assert transcription._ecrire(LIGNES, "txt").splitlines()[1] == LIGNES[1]["texte"]
    piege = transcription._ecrire([{"debut": 0, "fin": 1, "texte": "a\n\n00:01 --> 00:02\nb"}], "srt")
    assert piege.count("-->") == 1 and "\n\n" not in piege.strip()


@pytest.mark.parametrize("vers, ext", [("mp4", "mp4"), ("mkv", "mkv"), ("webm", "webm"), ("avi", "mkv")])
def test_video_avec_piste(film, tmp_path, vers, ext):
    """La piste s'ajoute après celles d'origine, sans toucher à l'image ni au son."""
    source = tmp_path / f"film.{vers}"
    codecs = ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-c:a", "libopus"] if vers == "webm" else ["-c:v", "mpeg4"] if vers == "avi" else ["-c", "copy"]
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(film), *codecs, str(source)], check=True)
    avant = [p["codec"] for p in media.pistes(media.ffmpeg_exe(), source)]
    for tour in (1, 2):   # la seconde fois, la vidéo a déjà des sous-titres
        sortie = transcription.creer_sous_titres(source, tmp_path, lambda p: None, LIGNES[:1], "video", "fr")
        assert sortie.suffix == f".{ext}"
        pistes = media.pistes(media.ffmpeg_exe(), sortie)
        assert [p["codec"] for p in pistes if p["genre"] != "sous_titre"] == avant
        ajoutes = [p for p in pistes if p["genre"] == "sous_titre"]
        assert len(ajoutes) == tour and ajoutes[-1]["langue"] == "fra"
        source = sortie.replace(tmp_path / f"encore.{ext}")


def test_langue_gardee_en_mov(film, tmp_path):
    """Le MOV ne connaît pas « deu » : l'allemand s'y écrit « ger »."""
    source = tmp_path / "film.mov"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(film), "-c", "copy", str(source)], check=True)
    for langue, code in (("de", "ger"), ("nl", "dut"), ("zh", "chi"), ("fr", "fra")):
        sortie = transcription.creer_sous_titres(source, tmp_path, lambda p: None, LIGNES[:1], "video", langue)
        assert [p["langue"] for p in media.pistes(media.ffmpeg_exe(), sortie) if p["genre"] == "sous_titre"] == [code]


@pytest.mark.parametrize("ext", ["mp4", "mov"])
def test_long_silence_ne_decale_rien(tmp_path, ext):
    """Après 35 min sans parole, ffmpeg seul remet le sous-titre suivant juste après le précédent."""
    source = tmp_path / f"long.{ext}"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=16x16:r=1:d=9100", "-c:v", "mpeg4", str(source)], check=True)
    lignes = [{"debut": d, "fin": d + 1, "texte": f"à {d}"} for d in (2400, 9000, 9010)]
    sortie = transcription.creer_sous_titres(source, tmp_path, lambda p: None, lignes, "video", "fr")
    relu = subprocess.run([media.ffmpeg_exe(), "-loglevel", "error", "-i", str(sortie), "-map", "0:s", "-f", "srt", "-"], capture_output=True, text=True, encoding="utf-8").stdout
    assert [t for bloc in relu.split("\n\n") if "à " in bloc for t in bloc.splitlines() if "-->" in t] == [
        "00:40:00,000 --> 00:40:01,000", "02:30:00,000 --> 02:30:01,000", "02:30:10,000 --> 02:30:11,000"]


def _faux_whisper(monkeypatch, corps):
    """Remplace whisper-cli.exe par un script Python."""
    vrai = subprocess.Popen
    monkeypatch.setattr(transcription, "whisper_exe", lambda: "whisper-cli.exe")
    monkeypatch.setattr(conversion, "_recuperer_modele", lambda chemin, *a: chemin)
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **o: vrai([sys.executable, "-c", corps, *cmd[1:]] if cmd[0] == "whisper-cli.exe" else cmd, **o))


BON = """import json,sys,wave
a = sys.argv; w = wave.open(a[a.index("-f") + 1]); assert (w.getframerate(), w.getnchannels()) == (16000, 1)
assert ":" not in a[a.index("-m") + 1] and a[a.index("-l") + 1] == "auto"
print("whisper_print_progress_callback: progress =  50%", flush=True)
t = [{"offsets": {"from": 0, "to": 1500}, "text": " Déjà  vu "}, {"offsets": {"from": 1500, "to": 1500}, "text": "x"}, {"offsets": {"from": 2000, "to": 3000}, "text": " "}]
open("ecoute.json", "w", encoding="utf-8").write(json.dumps({"result": {"language": "fr"}, "transcription": t}, ensure_ascii=False))"""


def test_transcrire(film, tmp_path, monkeypatch):
    source, suivi = tmp_path / "film.mp4", []
    source.write_bytes(film.read_bytes())
    _faux_whisper(monkeypatch, BON)
    monkeypatch.setattr(transcription, "DOSSIER", tmp_path)
    lu = json.loads(transcription.transcrire(source, tmp_path, suivi.append, "auto", "rapide").read_text(encoding="utf-8"))
    assert lu == {"langue": "fr", "lignes": [{"debut": 0, "fin": 1.5, "texte": "Déjà vu"}]}
    assert suivi == sorted(suivi) and suivi[-1] > 0.4 and not (tmp_path / "son.wav").exists()


def test_transcrire_echecs(film, tmp_path, monkeypatch):
    source = tmp_path / "film.mp4"
    source.write_bytes(film.read_bytes())
    monkeypatch.setattr(transcription, "DOSSIER", tmp_path)
    _faux_whisper(monkeypatch, "import sys; sys.exit(3)")
    with pytest.raises(conversion.ErreurConversion, match="arrêtée"):
        transcription.transcrire(source, tmp_path, lambda p: None, "fr", "precis")
    _faux_whisper(monkeypatch, "import time; print('progress = 10%', flush=True); time.sleep(60)")

    def retire(p):
        if p > 0.35:
            raise conversion.ErreurConversion("Retiré de la liste.")
    debut = time.monotonic()
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        transcription.transcrire(source, tmp_path, retire, "fr", "precis")
    assert time.monotonic() - debut < 20   # whisper arrêté tout de suite
    muet = tmp_path / "muet.mp4"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(film), "-an", "-c", "copy", str(muet)], check=True)
    with pytest.raises(conversion.ErreurConversion, match="pas de son"):
        transcription.transcrire(muet, tmp_path, lambda p: None, "fr", "rapide")
    monkeypatch.setattr(transcription, "whisper_exe", lambda: None)
    with pytest.raises(conversion.ErreurConversion, match="installée"):
        transcription.transcrire(source, tmp_path, lambda p: None, "fr", "rapide")


def test_routes(film, monkeypatch):
    def transcrire(source, dossier, progression, langue, modele):
        (dossier / "t.json").write_text(json.dumps({"langue": "fr", "lignes": LIGNES[:1]}), encoding="utf-8")
        return dossier / "t.json"
    monkeypatch.setattr(transcription, "transcrire", transcrire)
    with web.creer_app().test_client() as client:
        def finir(reponse):
            assert reponse.status_code == 200, reponse.get_json()
            jid = reponse.get_json()["id"]
            while (t := client.get(f"/api/job/{jid}").get_json())["status"] == "working":
                time.sleep(0.05)
            assert t["status"] == "done", t
            return jid, t
        recu = client.post("/api/couper/ajouter", data={"file": (io.BytesIO(film.read_bytes()), "Été.mp4")}).get_json()["id"]
        ecoute = lambda **d: client.post("/api/sous-titres/ecouter", json={"id": recu, "langue": "fr", "modele": "rapide", **d})   # noqa: E731
        assert ecoute(langue="-x").status_code == ecoute(modele="base").status_code == ecoute(modele=[]).status_code == 400 and ecoute(id="x").status_code == 409
        jid, _ = finir(ecoute())
        assert client.get(f"/api/sous-titres/lus/{jid}").get_json()["lignes"] == LIGNES[:1]
        assert jid not in [j["id"] for j in client.get("/api/jobs").get_json()]
        creer = lambda **d: client.post("/api/sous-titres/creer", json={"id": recu, "langue": "fr", "format": "srt", "lignes": LIGNES, **d})   # noqa: E731
        jid, t = finir(creer(lignes=[*LIGNES, {"debut": 5, "fin": 6, "texte": " "}]))
        assert t["name"] == "Été.srt" and client.get(f"/api/download/{jid}").data.decode().count("-->") == 2   # ligne vidée : absente
        assert finir(creer(format="video", lignes=LIGNES[:1]))[1]["name"] == "Été-sous-titres.mp4"
        for mauvaise in ({"debut": 2, "fin": 1, "texte": "a"}, {"debut": True, "fin": 3, "texte": "a"}, {"debut": 0, "fin": float("nan"), "texte": "a"}, {"debut": 0, "fin": 1}, 3):
            assert creer(lignes=[mauvaise]).status_code == 400
        assert creer(lignes=[]).status_code == creer(format="exe").status_code == creer(lignes="a").status_code == 400


def test_info_dit_si_la_partie_est_installee(monkeypatch):
    with web.creer_app().test_client() as client:
        monkeypatch.setattr(transcription, "whisper_exe", lambda: None)
        assert client.get("/api/info").get_json()["sous_titres"] is None
        monkeypatch.setattr(transcription, "whisper_exe", lambda: "whisper-cli.exe")
        monkeypatch.setattr(transcription, "modeles_presents", lambda: ["rapide"])
        assert client.get("/api/info").get_json()["sous_titres"] == ["rapide"]
