"""Messages d'erreur, journal, et programmes arrêtés avec Fily."""
import errno
import logging
import subprocess
import sys
import time

import pytest

import conversion
import fily
import web
from conversion import media, unreal
from web import creer_app, routes

LOCAL = "http://127.0.0.1:47815"


def _depuis(cause):
    e = conversion.ErreurConversion("Image illisible.")
    e.__cause__ = cause
    return e


@pytest.mark.parametrize("erreur,attendu", [
    (OSError(errno.ENOSPC, "plein"), conversion.DISQUE_PLEIN), (_depuis(OSError(errno.ENOSPC, "plein")), conversion.DISQUE_PLEIN),
    (MemoryError(), "Ce fichier est trop gros pour la mémoire de ce PC."), (_depuis(ValueError("x")), "Image illisible."),
    (RuntimeError("bug"), "Erreur inattendue.")])
def test_message(erreur, attendu):
    assert web._message_erreur(erreur, "Erreur inattendue.") == attendu


def test_envoi_sur_un_disque_plein(monkeypatch):
    def plein(*a):
        raise OSError(errno.ENOSPC, "plein")
    monkeypatch.setattr(web, "_poser", plein)
    r = creer_app().test_client().post("/api/convert", data={"file": (__import__("io").BytesIO(b"a;b"), "t.csv"), "target": "json"},
                                       base_url=LOCAL)
    assert r.status_code == 500 and r.json["error"] == conversion.DISQUE_PLEIN


def test_journal(monkeypatch, tmp_path):
    """L'erreur et sa cause sont dans le journal ; ni les requêtes, ni un fichier retiré de la liste."""
    monkeypatch.setattr(fily, "JOURNAL", tmp_path / "Fily" / "journal.txt")
    racine = logging.getLogger()
    avant = list(racine.handlers)
    fily._ouvrir_journal()
    try:
        web.TRAVAIL = tmp_path
        for abandon in (False, True):
            src = tmp_path / "x.xlsx"
            src.write_bytes(b"pas un classeur")
            tache = {"status": "working", "name": "x.csv", "abandon": abandon}
            routes._executer(tache, src, "csv", tmp_path / "rien")
            assert tache["status"] == "error"
        logging.getLogger("werkzeug").info("GET /")
        texte = fily.JOURNAL.read_text(encoding="utf-8")
        assert texte.count("Conversion vers csv") == 1 and "BadZipFile" in texte and "GET /" not in texte
    finally:
        for h in set(racine.handlers) - set(avant):
            racine.removeHandler(h)
            h.close()


@pytest.mark.skipif(sys.platform != "win32", reason="faux ffmpeg en .bat")
def test_ffmpeg_dit_que_le_disque_est_plein(monkeypatch, tmp_path):
    faux = tmp_path / "faux.bat"
    faux.write_text("@echo   Stream #0:0: Audio: pcm_s16le, 44100 Hz, mono, s16 1>&2\n@echo av_interleaved_write_frame(): No space left on device 1>&2\n@exit /b 1\n")
    monkeypatch.setattr(media, "ffmpeg_exe", lambda: str(faux))
    (tmp_path / "a.wav").write_bytes(b"x")
    with pytest.raises(conversion.ErreurConversion, match="disque est plein"):
        media.convertir_media(tmp_path / "a.wav", tmp_path / "a.mp3", "mp3", lambda p: None)


def test_unreal_s_arrete_avec_fily(monkeypatch):
    """L'outil est arrêté dès que le travail est abandonné, au lieu de finir seul après la fermeture."""
    lances = []
    vrai = subprocess.Popen
    monkeypatch.setattr(unreal, "fily_unreal_exe", lambda: sys.executable)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: lances.append(vrai(*a, **k)) or lances[-1])

    def abandon(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    debut = time.monotonic()
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        unreal.lancer_outil(["-c", "import time; time.sleep(60)"], abandon)
    assert time.monotonic() - debut < 10 and lances[0].poll() is not None
    assert unreal.lancer_outil(["-c", "import time; time.sleep(1); print('{\"type\": \"son\"}')"]) == {"type": "son"}
