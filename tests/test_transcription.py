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


# --- incrustés ---------------------------------------------------------------------------------------------------
STYLE = {"taille": 10, "couleur": "blanc", "fond": "contour", "position": "bas"}


def _bande(image, seuil=lambda p: min(p) > 200):
    """Rectangle, en parts de l'image, où se trouvent les pixels voulus ; None s'il n'y en a aucun."""
    pixels = image.load()
    trouves = [(x, y) for x in range(image.width) for y in range(image.height) if seuil(pixels[x, y])]
    if not trouves:
        return None
    xs, ys = zip(*trouves)
    return min(xs) / image.width, min(ys) / image.height, max(xs) / image.width, max(ys) / image.height


@pytest.fixture(scope="module")
def bleu(tmp_path_factory):
    """Quatre secondes de bleu, avec du son, en 320 × 180."""
    chemin = tmp_path_factory.mktemp("bleu") / "bleu.mkv"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=0x000060:s=320x180:d=4:r=10", "-f", "lavfi", "-i", "sine=d=4", str(chemin)], check=True)
    return chemin


def test_incruste_au_bon_moment_au_bon_endroit(bleu, tmp_path):
    from conversion import allegement
    source = tmp_path / "f.mkv"
    source.write_bytes(bleu.read_bytes())
    sortie = transcription.creer_sous_titres(source, tmp_path, lambda p: None, [{"debut": 1, "fin": 2, "texte": "Bonjour"}], "incruste", "fr", STYLE)
    exe = media.ffmpeg_exe()
    assert sortie.name == "resultat.mp4" and [(p["genre"], p["codec"]) for p in media.pistes(exe, sortie)] == [("video", "h264"), ("audio", "aac")]
    vues = [_bande(allegement._vue_video(exe, sortie, t)) for t in (.5, 1.5, 3)]
    assert vues[0] is None and vues[2] is None
    g, h, d, b = vues[1]
    assert (g + d) / 2 == pytest.approx(.5, abs=.03) and h > .7 and b < .98
    assert not list(tmp_path.glob("*.ass"))


@pytest.mark.parametrize("change, haut, couleur", [({}, .8, "blanc"), ({"position": "haut"}, .03, "blanc"), ({"position": "milieu"}, .45, "blanc"), ({"couleur": "jaune"}, .8, "jaune")])
def test_apercu_incruste(bleu, change, haut, couleur):
    vue = transcription.apercu_incruste(bleu, {"debut": 1, "fin": 2, "texte": "Bonjour"}, {**STYLE, **change})
    blanc, jaune = _bande(vue), _bande(vue, lambda p: p[0] > 200 and p[2] < 110)
    trouve = jaune if couleur == "jaune" else blanc
    assert trouve[1] == pytest.approx(haut, abs=.07) and (blanc is None) == (couleur == "jaune")


def test_bande_noire_et_taille(bleu):
    ligne, noir = {"debut": 1, "fin": 2, "texte": "Bonjour"}, lambda p: max(p) < 45
    large = lambda b: b[2] - b[0]   # noqa: E731
    contour, bande = (_bande(transcription.apercu_incruste(bleu, ligne, {**STYLE, "fond": f}), noir) for f in ("contour", "bande"))
    texte = _bande(transcription.apercu_incruste(bleu, ligne, {**STYLE, "fond": "bande"}))
    assert bande[0] < texte[0] and bande[2] > texte[2] and large(bande) > large(contour)
    petit = _bande(transcription.apercu_incruste(bleu, ligne, {**STYLE, "taille": 5}))
    assert large(petit) == pytest.approx(large(_bande(transcription.apercu_incruste(bleu, ligne, STYLE))) / 2, abs=.04)


def test_texte_piege_montre_tel_quel(bleu):
    r"""« {\an8} » enverrait la ligne en haut, « \N » la couperait en deux : ils se lisent, ils n'agissent pas."""
    vue = lambda texte: _bande(transcription.apercu_incruste(bleu, {"debut": 1, "fin": 2, "texte": texte}, STYLE))   # noqa: E731
    normal, piege = vue("ab"), vue(r"a{\an8}b")
    assert piege[1] > .7 and piege[2] - piege[0] > 2 * (normal[2] - normal[0])
    coupe = vue(r"aa\Nbb\hcc")
    assert coupe[1] > .75
    assert transcription._ecrire_ass([{"debut": 0, "fin": 3661.257, "texte": "a\n\n b  c"}], (10, 10), STYLE).splitlines()[-1] == r"Dialogue: 0,0:00:00.00,1:01:01.26,Fily,,0,0,0,,a\Nb c"


def test_telephone_et_pixels_larges(bleu, tmp_path):
    """Une vidéo debout reste debout, et des pixels qui ne sont pas carrés n'étirent pas les lettres."""
    exe, ligne = media.ffmpeg_exe(), {"debut": 1, "fin": 2, "texte": "OOO"}
    debout, large = tmp_path / "debout.mp4", tmp_path / "large.mkv"
    subprocess.run([exe, "-y", "-loglevel", "error", "-i", str(bleu), "-c:v", "libx264", "-an", str(tmp_path / "c.mp4")], check=True)
    subprocess.run([exe, "-y", "-loglevel", "error", "-display_rotation", "-90", "-i", str(tmp_path / "c.mp4"), "-c", "copy", str(debout)], check=True)
    subprocess.run([exe, "-y", "-loglevel", "error", "-i", str(bleu), "-vf", "scale=160:180,setsar=2", str(large)], check=True)
    vue = transcription.apercu_incruste(debout, ligne, STYLE)
    assert vue.size == (180, 320) and _bande(vue)[1] > .85
    vue, temoin = transcription.apercu_incruste(large, ligne, STYLE), transcription.apercu_incruste(bleu, ligne, STYLE)
    assert vue.size == (320, 180) and _bande(vue) == pytest.approx(_bande(temoin), abs=.02)


def test_incruste_par_le_serveur_et_refus(bleu, monkeypatch, tmp_path):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    jid = client.post("/api/couper/ajouter", data={"file": (io.BytesIO(bleu.read_bytes()), "Mer.mkv")}).json["id"]
    ligne = {"debut": 1, "fin": 2, "texte": "Oui"}
    r = client.post("/api/sous-titres/apercu", json={"id": jid, "ligne": ligne, "style": STYLE})
    assert r.data[:2] == b"\xff\xd8"
    demande = {"id": jid, "lignes": [ligne], "langue": "fr", "format": "incruste", "style": STYLE}
    tid, fin = client.post("/api/sous-titres/creer", json=demande).json["id"], time.time() + 60
    while (tache := client.get(f"/api/job/{tid}").json)["status"] == "working" and time.time() < fin:
        time.sleep(0.02)
    assert tache["status"] == "done" and tache["name"] == "Mer-sous-titres.mp4"
    for mauvais in ({"taille": 1}, {"taille": "6"}, {"taille": True}, {"taille": float("nan")}, {"couleur": "vert"}, {"couleur": []}, {"fond": "flou"}, {"position": None}):
        for url, d in (("creer", demande), ("apercu", {"id": jid, "ligne": ligne})):
            assert client.post(f"/api/sous-titres/{url}", json={**d, "style": {**STYLE, **mauvais}}).status_code == 400, mauvais
    assert client.post("/api/sous-titres/creer", json={**demande, "style": None}).status_code == 400
    assert client.post("/api/sous-titres/apercu", json={"id": jid, "ligne": {}, "style": STYLE}).status_code == 400
    assert client.post("/api/sous-titres/apercu", json={"id": "x", "ligne": ligne, "style": STYLE}).status_code == 409
    son = tmp_path / "s.wav"
    subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=3", str(son)], check=True)
    jid = client.post("/api/couper/ajouter", data={"file": (io.BytesIO(son.read_bytes()), "s.wav")}).json["id"]
    r = client.post("/api/sous-titres/apercu", json={"id": jid, "ligne": ligne, "style": STYLE})
    assert r.status_code == 422 and "pas d'image" in r.json["error"]
