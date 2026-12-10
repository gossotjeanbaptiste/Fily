"""Serveur web local de Fily (Flask, 127.0.0.1 uniquement)."""
import atexit
import io
import os
import shutil
import tempfile
import threading
import uuid
import zipfile
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file, send_from_directory
from werkzeug.utils import secure_filename

from . import __version__
from .convert import ConversionError, catalog, convert, ext_of, family, targets

STATIC = Path(__file__).resolve().parent / "static"


def create_app():
    app = Flask(__name__, static_folder=None)
    app.json.sort_keys = False  # familles dans l'ordre images, audio, vidéo, données
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 ** 3  # 8 Go : grosses vidéos
    work = Path(tempfile.mkdtemp(prefix="fily-"))
    atexit.register(shutil.rmtree, work, ignore_errors=True)
    jobs = {}  # id -> {status: working|done|error, progress, name, size, error, out}

    @app.before_request
    def local_only():
        # refuse les requêtes venues d'autres sites (DNS rebinding, formulaires piégés) : Fily ne répond qu'à lui-même
        host = request.host.split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            abort(403)
        origin = request.headers.get("Origin")
        if request.method == "POST" and origin and origin != request.host_url.rstrip("/"):
            abort(403)

    @app.get("/")
    def index():
        return send_from_directory(STATIC, "index.html")

    @app.get("/static/<path:name>")
    def static_file(name):
        return send_from_directory(STATIC, name)

    @app.get("/api/info")
    def info():
        return jsonify(version=__version__, formats=catalog())

    @app.get("/api/targets")
    def api_targets():
        ext = ext_of(request.args.get("name", ""))
        return jsonify(ext=ext, family=family(ext), targets=targets(ext))

    @app.post("/api/convert")
    def api_convert():
        f, target = request.files.get("file"), request.form.get("target", "")
        if not f or not f.filename:
            return jsonify(error="Aucun fichier reçu."), 400
        jid = uuid.uuid4().hex
        jdir = work / jid
        jdir.mkdir()
        # secure_filename retire les accents : on garde le nom d'origine pour le téléchargement
        src = jdir / (secure_filename(f.filename) or f"fichier.{ext_of(f.filename)}")
        if ext_of(src.name) != ext_of(f.filename):
            src = src.with_name(f"fichier.{ext_of(f.filename)}")
        f.save(src)
        job = {"status": "working", "progress": None, "name": f"{Path(f.filename).stem}.{target}"}
        jobs[jid] = job

        def run():
            try:
                job["out"] = convert(src, target, jdir, lambda p: job.update(progress=round(p, 3)))
                job.update(status="done", progress=1.0, size=job["out"].stat().st_size)
            except ConversionError as e:
                job.update(status="error", error=str(e))
            except Exception:  # bug inattendu : message lisible plutôt qu'une conversion figée
                job.update(status="error", error="Erreur inattendue pendant la conversion.")
            finally:
                src.unlink(missing_ok=True)

        threading.Thread(target=run, daemon=True).start()
        return jsonify(id=jid)

    @app.get("/api/job/<jid>")
    def api_job(jid):
        job = jobs.get(jid) or abort(404)
        return jsonify({k: v for k, v in job.items() if k != "out"})

    @app.get("/api/download/<oid>")
    def download(oid):
        job = jobs.get(oid)
        if not job or job["status"] != "done":
            abort(404)
        return send_file(job["out"], as_attachment=True, download_name=job["name"])

    @app.post("/api/zip")
    def api_zip():
        ids = [i for i in (request.get_json(silent=True) or {}).get("ids", []) if jobs.get(i, {}).get("status") == "done"]
        if not ids:
            return jsonify(error="Aucun fichier converti à télécharger."), 400
        buf, used = io.BytesIO(), set()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i in ids:
                path, name = jobs[i]["out"], jobs[i]["name"]
                stem, n = Path(name), 1
                while name in used:  # deux fichiers du même nom : photo.png, photo (2).png
                    n += 1
                    name = f"{stem.stem} ({n}){stem.suffix}"
                used.add(name)
                z.write(path, name)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="fily.zip", mimetype="application/zip")

    @app.post("/api/quit")
    def api_quit():
        threading.Timer(0.3, lambda: os._exit(0)).start()  # laisse partir la réponse avant de couper
        return jsonify(ok=True)

    return app
