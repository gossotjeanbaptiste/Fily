"""Téléchargement par lien (yt-dlp) : sans réseau, yt-dlp est remplacé par de fausses sorties, sauf dans le dernier test,
où le vrai lit un petit site local."""
import http.server
import io
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from PIL import Image

import conversion
import telechargement
import web
from conversion import media
from web import creer_app

LOCAL = "http://127.0.0.1:47815"
DENO_REEL = telechargement.deno_exe


@pytest.fixture(autouse=True)
def _sans_deno(monkeypatch):
    """Les tests ne téléchargent rien."""
    monkeypatch.setattr(telechargement, "deno_exe", lambda: None)


# sortie réelle de yt-dlp (raccourcie) pour une vidéo YouTube en image + son séparés
SORTIE_VIDEO = """[youtube] Extracting URL: https://www.youtube.com/watch?v=aqz-KE-bpKQ
[info] aqz-KE-bpKQ: Downloading 1 format(s): 396+251
[download] Destination: x\\media.f396.mp4
fily 0 100 NA
fily 50 100 NA
fily 100 100 NA
[download] Destination: x\\media.f251.webm
fily 0 NA 200.0
fily 200 NA 200.0
[Merger] Merging formats into "x\\media.mp4"
"""


@pytest.mark.parametrize("url, ok", [
    ("https://www.youtube.com/watch?v=aqz-KE-bpKQ", True),
    ("http://vimeo.com/1", True),
    ("file:///C:/Windows/win.ini", False),
    ("ftp://exemple.fr/a", False),
    ("youtube.com/watch?v=1", False),
    ("http://localhost:47815/api/quit", False),
    ("http://127.0.0.1/", False),
    ("http://192.168.1.10/video", False),
    ("http://[::1]/", False),
    ("http://imprimante.local/", False),
])
def test_valider_lien(url, ok):
    assert (telechargement.valider_lien(url) is None) is ok


def test_message_erreur():
    m = telechargement._message_erreur
    assert m("ERROR: [youtube] abc: Private video. Sign in if you've been granted access") == "Cette vidéo est privée."
    assert "connexion au site" in m("ERROR: [instagram] x: Requested content is not available, rate-limit reached or login required")
    assert m("ERROR: Unsupported URL: https://exemple.fr") == "Ce site n'est pas pris en charge."
    assert "(DRM)" in m("ERROR: [DRM] The requested site is known to use DRM protection. It will NOT be supported.")
    assert "(DRM)" in m("ERROR: [site] 123: This video is DRM protected")
    assert m("ERROR: [youtube] xxxxxxxxxxx: This video is unavailable") == "Contenu introuvable ou supprimé."
    assert "Internet" in m("ERROR: [generic] Unable to download webpage: <urlopen error [Errno 11001] getaddrinfo failed>")
    assert "réessayez" in m("ERROR: unable to download video data: HTTP Error 403: Forbidden")
    assert m("n'importe quoi") == "Téléchargement impossible depuis ce lien."
    assert all("—" not in t and "·" not in t for _, t in sys.modules["telechargement._message_erreur"].MESSAGES)


def _faux_exe(monkeypatch, tmp_path):
    exe = tmp_path / "yt-dlp.exe"
    exe.write_bytes(b"")
    monkeypatch.setattr(telechargement, "yt_dlp_exe", lambda: exe)


def test_infos_video_et_playlist(monkeypatch, tmp_path):
    _faux_exe(monkeypatch, tmp_path)
    vues = []

    def run(cmd, **kw):
        vues.append(cmd)
        corps = {"_type": "playlist", "title": "Ma liste", "entries": [
            {"url": f"https://www.youtube.com/watch?v={i}", "title": f"V{i}", "duration": 10} for i in range(250)]
            + [{"url": "pas-un-lien"}]} if "playlist" in cmd[-1] else {
            "title": "Été", "duration": 635, "extractor_key": "Youtube", "thumbnail": "https://i/x.jpg",
            "formats": [{"height": 1080, "vcodec": "vp9", "fps": 60}, {"height": 720, "vcodec": "avc1", "fps": 29.97},
                        {"height": 1080, "vcodec": "av01", "fps": 30}, {"height": 1080, "vcodec": "avc1", "fps": 60.0},
                        {"height": 480, "vcodec": "h264"}, {"vcodec": "none"}, {"height": 2160, "vcodec": "none"}]}
        return type("R", (), {"returncode": 0, "stdout": json.dumps(corps), "stderr": ""})

    monkeypatch.setattr(telechargement.infos.__globals__["subprocess"], "run", run)
    v = telechargement.infos("https://www.youtube.com/watch?v=1&list=PL1")
    assert v["title"] == "Été" and v["qualities"] == [
        {"height": 1080, "fps": [60, 30]}, {"height": 720, "fps": [30]}, {"height": 480, "fps": []}]
    assert v["title"] == "Été" and v["targets"][:1] == ["mp4"] and "mp3" in v["targets"]
    assert vues[0][-2:] == ["--", "https://www.youtube.com/watch?v=1&list=PL1"]
    assert {"--ignore-config", "--no-playlist", "--flat-playlist", "-J"} <= set(vues[0])
    p = telechargement.infos("https://www.youtube.com/playlist?list=PL1")
    assert p["playlist"] == "Ma liste" and len(p["entries"]) == telechargement.MAX_PLAYLIST and p["total"] == 250


def test_infos_son_seul_et_erreur(monkeypatch, tmp_path):
    _faux_exe(monkeypatch, tmp_path)
    module = telechargement.infos.__globals__["subprocess"]
    monkeypatch.setattr(module, "run", lambda cmd, **kw: type("R", (), {
        "returncode": 0, "stdout": json.dumps({"title": "Son", "formats": [{"vcodec": "none"}]}), "stderr": ""}))
    assert telechargement.infos("https://soundcloud.com/a/b")["targets"] == telechargement.AUDIO
    monkeypatch.setattr(module, "run", lambda cmd, **kw: type("R", (), {
        "returncode": 1, "stdout": "", "stderr": "ERROR: Unsupported URL: https://exemple.fr"}))
    with pytest.raises(conversion.ErreurConversion, match="pas pris en charge"):
        telechargement.infos("https://exemple.fr")


class _FauxPopen:
    """Remplace subprocess.Popen : rejoue une sortie de yt-dlp et crée le fichier final."""
    def __init__(self, sortie, code=0, cree=True):
        self.sortie, self.code, self.cree, self.cmd = sortie, code, cree, None

    def __call__(self, cmd, **kw):
        self.cmd = cmd
        if self.cree:
            Path(cmd[cmd.index("-o") + 1].replace("%(ext)s", "mp4" if "--merge-output-format" in cmd else cmd[cmd.index("--audio-format") + 1])).write_bytes(b"x")
        self.stdout, self.returncode = io.StringIO(self.sortie), self.code
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_telecharger_video_progression_et_commande(monkeypatch, tmp_path):
    _faux_exe(monkeypatch, tmp_path)
    faux = _FauxPopen(SORTIE_VIDEO)
    monkeypatch.setattr(telechargement.telecharger.__globals__["subprocess"], "Popen", faux)
    vals = []
    out = telechargement.telecharger("https://www.youtube.com/watch?v=1", "mp4", 720, 30, tmp_path, vals.append)
    assert out == tmp_path / "media.mp4"
    # deux flux : chacun remplit sa moitié de la barre, puis l'assemblage n'a pas de pourcentage
    assert vals == [0.0, 0.25, 0.5, 0.5, 1.0, None]
    c = faux.cmd
    assert c[-2:] == ["--", "https://www.youtube.com/watch?v=1"]
    assert {"--ignore-config", "--no-playlist", "--ffmpeg-location"} <= set(c)
    assert c[c.index("-f") + 1] == "bv*[height<=?720][fps<=?30]+ba/b[height<=?720][fps<=?30]" and c[c.index("--merge-output-format") + 1] == "mp4"


def test_analyse_du_collage_reprise_puis_refaite_si_elle_echoue(monkeypatch, tmp_path):
    """Le téléchargement reprend l'analyse du lien ; si les adresses ne marchent plus, il repart du lien."""
    _faux_exe(monkeypatch, tmp_path)
    monkeypatch.setattr(telechargement, "ANALYSES", {})
    monkeypatch.setattr(telechargement, "MAX_ANALYSES", 2)
    monkeypatch.setattr(telechargement.infos.__globals__["subprocess"], "run", lambda cmd, **kw: type("R", (), {
        "returncode": 0, "stdout": '{"title": "Été"}', "stderr": ""}))
    for i in range(3):
        telechargement.infos(f"https://x.fr/{i}")
    assert list(telechargement.ANALYSES) == ["https://x.fr/1", "https://x.fr/2"]   # les plus récentes seulement
    cmds = []

    def popen(codes):
        def lancer(cmd, **kw):
            cmds.append(cmd)
            if "--load-info-json" in cmd:
                assert Path(cmd[-1]).read_text(encoding="utf-8") == '{"title": "Été"}'
            code = codes.pop(0)
            return _FauxPopen("ERROR: HTTP Error 403: Forbidden\n" if code else SORTIE_VIDEO, code, cree=not code)(cmd, **kw)
        return lancer
    module = telechargement.telecharger.__globals__["subprocess"]
    monkeypatch.setattr(module, "Popen", popen([0, 1, 0]))
    telechargement.telecharger("https://x.fr/2", "mp4", None, None, tmp_path, lambda p: None)
    assert len(cmds) == 1 and cmds[0][-2] == "--load-info-json" and not (tmp_path / "analyse.json").exists()
    telechargement.telecharger("https://x.fr/2", "mp4", None, None, tmp_path, lambda p: None)
    assert len(cmds) == 3 and cmds[2][-2:] == ["--", "https://x.fr/2"] and "https://x.fr/2" not in telechargement.ANALYSES
    monkeypatch.setattr(telechargement, "VALIDITE", 0)   # trop ancienne : pas essayée
    monkeypatch.setattr(module, "Popen", popen([0]))
    telechargement.telecharger("https://x.fr/1", "mp4", None, None, tmp_path, lambda p: None)
    assert cmds[3][-2:] == ["--", "https://x.fr/1"]


def test_deno_recupere_une_fois_et_verifie(monkeypatch, tmp_path):
    """Archive refusée si son empreinte diffère, pas de nouvel essai tout de suite, puis récupérée une seule fois."""
    import hashlib
    import zipfile
    import mise_a_jour
    module, exe, demandes = sys.modules["telechargement.deno_exe"], tmp_path / "Fily" / "deno-1.exe", []
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("deno.exe", b"moteur")

    def faux(url, dest, timeout):
        demandes.append(url)
        Path(dest).write_bytes(archive.getvalue())
    monkeypatch.setattr(telechargement, "deno_exe", DENO_REEL)
    monkeypatch.setattr(telechargement, "DENO_EXE", exe)
    monkeypatch.setattr(mise_a_jour, "_telecharger", faux)
    monkeypatch.setattr(module, "ECHEC", None)
    assert telechargement.moteur_js() == [] and telechargement.moteur_js() == []   # mauvaise empreinte
    assert len(demandes) == 1 and list(exe.parent.iterdir()) == []
    monkeypatch.setattr(module, "ECHEC", None)   # dix minutes plus tard
    monkeypatch.setattr(telechargement, "DENO_SHA256", hashlib.sha256(archive.getvalue()).hexdigest())
    assert telechargement.moteur_js() == telechargement.moteur_js() == ["--js-runtimes", f"deno:{exe}"]
    assert len(demandes) == 2 and exe.read_bytes() == b"moteur" and list(exe.parent.iterdir()) == [exe]


def test_telecharger_audio_meilleure_qualite_et_erreur(monkeypatch, tmp_path):
    _faux_exe(monkeypatch, tmp_path)
    module = telechargement.telecharger.__globals__["subprocess"]
    faux = _FauxPopen("[download] Destination: a.webm\nfily 5 10 NA\n[ExtractAudio] Destination: a.mp3\n")
    monkeypatch.setattr(module, "Popen", faux)
    assert telechargement.telecharger("https://x.fr/v", "mp3", None, None, tmp_path, lambda p: None).name == "media.mp3"
    assert faux.cmd[faux.cmd.index("-f") + 1] == "ba/b" and "-x" in faux.cmd and "--embed-thumbnail" in faux.cmd
    # pochette refusée : le son, déjà complet, est rendu sans elle ; un son inachevé (extraction ratée) ne l'est pas
    refus = '[ExtractAudio] Destination: a.mp3\n{}ERROR: Postprocessing: Conversion failed!\n'
    monkeypatch.setattr(module, "Popen", _FauxPopen(refus.format('[Metadata] Adding metadata to "a.mp3"\n'), code=1))
    assert telechargement.telecharger("https://x.fr/v", "mp3", None, None, tmp_path, lambda p: None).name == "media.mp3"
    monkeypatch.setattr(module, "Popen", _FauxPopen(refus.format(""), code=1))
    with pytest.raises(conversion.ErreurConversion):
        telechargement.telecharger("https://x.fr/v", "mp3", None, None, tmp_path, lambda p: None)
    faux = _FauxPopen("ERROR: [youtube] abc: Private video\n", code=1, cree=False)
    monkeypatch.setattr(module, "Popen", faux)
    with pytest.raises(conversion.ErreurConversion, match="privée"):
        telechargement.telecharger("https://x.fr/v", "webm", None, None, tmp_path / "vide", lambda p: None)
    assert faux.cmd[faux.cmd.index("-f") + 1] == "bv*+ba/b"


def _attendre(client, jid):
    for _ in range(200):
        t = client.get(f"/api/job/{jid}", base_url=LOCAL).json
        if t["status"] != "working":
            return t
        time.sleep(0.05)
    raise AssertionError("tâche bloquée")


def test_routes_lien_puis_reconversion(monkeypatch):
    client = creer_app().test_client()
    r = client.post("/api/lien/infos", json={"url": "file:///C:/x"}, base_url=LOCAL)
    assert r.status_code == 400
    r = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "gif"}, base_url=LOCAL)
    assert r.status_code == 400 and r.json["error"] == "Format non proposé pour un lien."
    r = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "mp4", "height": "1080; rm"}, base_url=LOCAL)
    assert r.status_code == 400
    r = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "mp4", "fps": 60.5}, base_url=LOCAL)
    assert r.status_code == 400 and "images par seconde" in r.json["error"]

    def faux_telecharger(url, cible, hauteur, fps, dossier, progression):  # un PNG : la reconversion se teste sans ffmpeg
        progression(0.5)
        progression(None)
        Image.new("RGB", (4, 4)).save(dossier / "media.png")
        return dossier / "media.png"

    monkeypatch.setattr(telechargement, "telecharger", faux_telecharger)
    r = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "mp4", "height": 720, "fps": 60,
                                                     "title": 'Ma vidéo: "test"/1'}, base_url=LOCAL)
    jid = r.json["id"]
    t = _attendre(client, jid)
    assert t["status"] == "done" and t["name"] == "Ma vidéo test 1.mp4" and t["detected"]["ext"] == "png"
    assert client.get(f"/api/download/{jid}", base_url=LOCAL).status_code == 200
    # le fichier téléchargé se reconvertit comme un fichier déposé, avec les mêmes garde-fous
    r = client.post("/api/convert", data={"job": jid, "target": "jpg"}, base_url=LOCAL)
    t2 = _attendre(client, r.json["id"])
    assert t2["status"] == "done" and t2["name"] == "Ma vidéo test 1.jpg"
    assert client.post("/api/convert", data={"job": jid, "target": "mp3"}, base_url=LOCAL).status_code == 422
    assert web.TACHES[jid]["out"].exists()  # la source du lien reste téléchargeable
    assert client.post("/api/convert", data={"job": "inconnu", "target": "jpg"}, base_url=LOCAL).status_code == 400


def test_lien_retire_pendant_le_telechargement(monkeypatch):
    """Retiré de la liste : le téléchargement s'arrête (sa progression lève) et son dossier est effacé."""
    import time
    client = creer_app().test_client()

    def long_telecharger(url, cible, hauteur, fps, dossier, progression):
        for i in range(400):   # 20 s si rien ne l'arrête
            progression(i / 400)
            time.sleep(0.05)
        raise AssertionError("jamais arrêté")
    monkeypatch.setattr(telechargement, "telecharger", long_telecharger)
    jid = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "mp4"}, base_url=LOCAL).json["id"]
    time.sleep(0.3)
    client.delete(f"/api/job/{jid}", base_url=LOCAL)
    for _ in range(40):
        if jid not in web.TACHES:
            break
        time.sleep(0.05)
    assert jid not in web.TACHES and not (web.TRAVAIL / jid).exists()


def test_yt_dlp_exe_copie_une_fois_dans_un_dossier_inscriptible(monkeypatch, tmp_path):
    embarque, local = tmp_path / "embarque", tmp_path / "local"
    embarque.mkdir()
    (embarque / "yt-dlp.exe").write_bytes(b"v1")
    monkeypatch.setattr(telechargement, "DOSSIER", local)
    monkeypatch.setattr(sys, "_MEIPASS", str(embarque), raising=False)  # comme dans l'exe compilé
    exe = telechargement.yt_dlp_exe()
    assert exe == local / "yt-dlp.exe" and exe.read_bytes() == b"v1" and not (local / "yt-dlp.tmp").exists()
    exe.write_bytes(b"v2 mis a jour par -U")
    assert telechargement.yt_dlp_exe().read_bytes() == b"v2 mis a jour par -U"  # la copie à jour n'est pas écrasée
    monkeypatch.setattr(telechargement, "DOSSIER", tmp_path / "autre")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "vide"), raising=False)
    assert telechargement.yt_dlp_exe() is None


def test_mettre_a_jour_outil_une_fois_par_jour(monkeypatch, tmp_path):
    module = sys.modules["telechargement.mettre_a_jour_outil"]
    lancees = []

    class FauxThread:  # exécute tout de suite, sans vrai fil
        def __init__(self, target, args, kwargs, daemon):
            self.appel = lambda: target(*args, **kwargs)

        def start(self):
            self.appel()

    monkeypatch.setattr(module.threading, "Thread", FauxThread)
    monkeypatch.setattr(module.subprocess, "run", lambda cmd, **kw: lancees.append(cmd))
    monkeypatch.setattr(telechargement, "DOSSIER", tmp_path)
    monkeypatch.setattr(telechargement, "yt_dlp_exe", lambda: tmp_path / "yt-dlp.exe")
    telechargement.mettre_a_jour_outil()
    telechargement.mettre_a_jour_outil()  # même jour : rien
    assert lancees == [[str(tmp_path / "yt-dlp.exe"), "-U"]]
    (tmp_path / "yt-dlp-maj.txt").write_text("2000-01-01")
    telechargement.mettre_a_jour_outil()  # autre jour : relancé
    assert len(lancees) == 2

    (tmp_path / "yt-dlp-maj.txt").unlink()
    monkeypatch.setattr(telechargement, "yt_dlp_exe", lambda: None)
    telechargement.mettre_a_jour_outil()  # pas d'exe : rien, et pas de marque (on réessaiera)
    assert len(lancees) == 2 and not (tmp_path / "yt-dlp-maj.txt").exists()

    def casse():
        raise PermissionError("dossier en lecture seule")
    monkeypatch.setattr(telechargement, "yt_dlp_exe", casse)
    telechargement.mettre_a_jour_outil()  # une erreur n'empêche jamais Fily de démarrer


def test_infos_site_qui_ne_repond_pas_et_sans_yt_dlp(monkeypatch, tmp_path):
    _faux_exe(monkeypatch, tmp_path)
    module = telechargement.infos.__globals__["subprocess"]

    def lent(cmd, **kw):
        raise module.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(module, "run", lent)
    with pytest.raises(conversion.ErreurConversion, match="ne répond pas"):
        telechargement.infos("https://x.fr/v")
    monkeypatch.setattr(telechargement, "yt_dlp_exe", lambda: None)
    for appel in (lambda: telechargement.infos("https://x.fr/v"),
                  lambda: telechargement.telecharger("https://x.fr/v", "mp3", None, None, tmp_path, lambda p: None)):
        with pytest.raises(conversion.ErreurConversion, match="introuvable"):
            appel()


def test_route_infos(monkeypatch):
    client = creer_app().test_client()
    monkeypatch.setattr(telechargement, "infos", lambda url: {"title": url})
    assert client.post("/api/lien/infos", json={"url": " https://x.fr/v "}, base_url=LOCAL).json == {"title": "https://x.fr/v"}

    def refuse(url):
        raise conversion.ErreurConversion("Cette vidéo est privée.")
    monkeypatch.setattr(telechargement, "infos", refuse)
    r = client.post("/api/lien/infos", json={"url": "https://x.fr/v"}, base_url=LOCAL)
    assert r.status_code == 422 and r.json["error"] == "Cette vidéo est privée."
    assert client.post("/api/lien/infos", data="pas du json", base_url=LOCAL).status_code == 400
    assert client.post("/api/lien/infos", json={"url": "https://x.fr/v"}, base_url="http://evil.com").status_code == 403


def test_route_telecharger_erreurs_dans_la_tache(monkeypatch):
    client = creer_app().test_client()
    for erreur, message in ((conversion.ErreurConversion("Cette vidéo est privée."), "Cette vidéo est privée."),
                            (RuntimeError("bug"), "Erreur inattendue pendant le téléchargement.")):
        def echoue(*a, e=erreur):
            raise e
        monkeypatch.setattr(telechargement, "telecharger", echoue)
        r = client.post("/api/lien/telecharger", json={"url": "https://x.fr/v", "target": "mp3"}, base_url=LOCAL)
        t = _attendre(client, r.json["id"])
        assert t["status"] == "error" and t["error"] == message and "out" not in t
        assert client.get(f"/api/download/{r.json['id']}", base_url=LOCAL).status_code == 404


def test_page_d_accueil_a_les_deux_pages():
    client = creer_app().test_client()
    html = client.get("/", base_url=LOCAL).get_data(as_text=True)
    assert 'data-page="convertir"' in html and 'data-page="telecharger"' in html and 'href="#telecharger"' in html
    for js in ("js/pages/liens.js", "js/commun/pages.js"):
        assert f'src="/static/{js}"' in html and client.get(f"/static/{js}", base_url=LOCAL).status_code == 200
    assert "—" not in html and "·" not in html


YT_DLP = Path(__file__).resolve().parent.parent / "outils" / "yt-dlp.exe"


@pytest.fixture(scope="module")
def page_locale(tmp_path_factory):
    """Adresse d'une page, servie par ce PC, qui décrit un son : titre, auteur et vignette."""
    dossier = tmp_path_factory.mktemp("site")
    subprocess.run([media.ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=1", str(dossier / "son.m4a")], check=True)
    Image.linear_gradient("L").convert("RGB").save(dossier / "vignette.webp")

    class Site(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args):
            super().__init__(*args, directory=str(dossier))

        def log_message(self, *a):
            pass
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site) as serveur:
        url = f"http://127.0.0.1:{serveur.server_port}"
        fiche = {"@context": "https://schema.org", "@type": "VideoObject", "name": "Été", "author": {"@type": "Person", "name": "Zoé"},
                 "contentUrl": f"{url}/son.m4a", "thumbnailUrl": [f"{url}/vignette.webp"], "description": "blabla " * 8000}
        (dossier / "page.html").write_text(f'<html><head><script type="application/ld+json">{json.dumps(fiche)}</script></head></html>',
                                           encoding="utf-8")
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        yield f"{url}/page.html"
        serveur.shutdown()


@pytest.mark.skipif(not YT_DLP.exists(), reason="yt-dlp.exe absent de outils/ (installeur/recuperer_yt_dlp.py)")
@pytest.mark.parametrize("cible", telechargement.AUDIO)
def test_vrai_yt_dlp_titres_et_pochette(monkeypatch, tmp_path, page_locale, cible):
    """Chaque format de son proposé est accepté par yt-dlp, et garde le titre, l'artiste et la pochette."""
    monkeypatch.setattr(telechargement, "yt_dlp_exe", lambda: YT_DLP)
    sortie = telechargement.telecharger(page_locale, cible, None, None, tmp_path, lambda p: None)
    entete = media._entete(media.ffmpeg_exe(), sortie)
    assert "Été" in entete and "Zoé" in entete and "blabla" not in entete and page_locale not in entete
    assert ("(attached pic)" in entete) is (cible != "wav")
