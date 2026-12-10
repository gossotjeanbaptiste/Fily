"""Conversions de Fily : images (Pillow), audio/vidéo (ffmpeg), données (csv/json/openpyxl). Tout reste local."""
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

try:  # photos d'iPhone (HEIC/HEIF)
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF = True
except ImportError:
    HEIF = False

IMAGE_IN = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tif", "tiff", "ico"} | ({"heic", "heif"} if HEIF else set())
IMAGE_OUT = ["png", "jpg", "webp", "bmp", "gif", "tiff", "ico", "pdf"]
AUDIO_IN = {"mp3", "wav", "flac", "ogg", "m4a", "aac", "opus", "wma"}
AUDIO_OUT = ["mp3", "wav", "flac", "ogg", "m4a"]
VIDEO_IN = {"mp4", "webm", "mkv", "mov", "avi", "wmv", "flv", "m4v"}
VIDEO_OUT = ["mp4", "webm", "mkv", "mov", "avi", "gif"]
DATA_IN = {"csv", "json", "xlsx"}
DATA_OUT = ["csv", "json", "xlsx"]

FAMILIES = {"image": IMAGE_IN, "audio": AUDIO_IN, "video": VIDEO_IN, "data": DATA_IN}
OUTPUTS = {"image": IMAGE_OUT, "audio": AUDIO_OUT, "video": VIDEO_OUT + AUDIO_OUT, "data": DATA_OUT}


class ConversionError(Exception):
    """Erreur montrée telle quelle à l'utilisateur (message en français)."""


def ext_of(name):
    return Path(name).suffix.lower().lstrip(".")


def family(ext):
    return next((f for f, exts in FAMILIES.items() if ext in exts), None)


def targets(ext):
    """Formats de sortie possibles pour une extension d'entrée (sans elle-même)."""
    same = {"jpeg": "jpg", "tif": "tiff"}.get(ext, ext)
    return [t for t in OUTPUTS.get(family(ext), []) if t != same]


def catalog():
    """Ce que l'interface affiche : familles, extensions acceptées et sorties."""
    return {f: {"in": sorted(FAMILIES[f]), "out": OUTPUTS[f]} for f in FAMILIES}


def convert(src, target, out_dir, progress=lambda fraction: None):
    """Convertit src vers l'extension target dans out_dir ; renvoie le chemin produit.
    progress(f) reçoit l'avancement entre 0 et 1 (audio/vidéo ; les autres conversions sont quasi instantanées)."""
    src, target = Path(src), target.lower()
    ext = ext_of(src.name)
    if target not in targets(ext):
        raise ConversionError(f"Conversion {ext.upper() or '?'} → {target.upper()} non prise en charge.")
    dst = Path(out_dir) / f"{src.stem}.{target}"
    if family(ext) in ("audio", "video"):
        _media(src, dst, target, progress)
    else:
        {"image": _image, "data": _data}[family(ext)](src, dst, target)
    if not dst.exists() or dst.stat().st_size == 0:
        raise ConversionError("La conversion n'a produit aucun fichier.")
    return dst


# --- images -------------------------------------------------------------------------------------------------

def _image(src, dst, target):
    try:
        im = Image.open(src)
        im.load()
    except Exception as e:
        raise ConversionError("Image illisible ou endommagée.") from e
    animated = getattr(im, "n_frames", 1) > 1
    if target in ("jpg", "bmp", "pdf") and im.mode != "RGB":
        im = _flatten(im)
    elif im.mode not in ("RGB", "RGBA", "L", "LA", "P", "1"):
        im = im.convert("RGBA")
    fmt = {"jpg": "JPEG", "tiff": "TIFF", "ico": "ICO"}.get(target, target.upper())
    opts = {"jpg": {"quality": 92}, "webp": {"quality": 90}, "ico": {"sizes": [(s, s) for s in (16, 32, 48, 64, 128, 256) if s <= max(im.size)] or [im.size]}}.get(target, {})
    if animated and target in ("gif", "webp"):
        opts["save_all"] = True
    im.save(dst, fmt, **opts)


def _flatten(im):
    """Transparence -> fond blanc (JPG, BMP et PDF n'ont pas de canal alpha)."""
    im = im.convert("RGBA")
    bg = Image.new("RGB", im.size, "white")
    bg.paste(im, mask=im.getchannel("A"))
    return bg


# --- audio / vidéo -----------------------------------------------------------------------------------------

def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def _media(src, dst, target, progress):
    exe = ffmpeg_exe()
    if not exe:
        raise ConversionError("ffmpeg est introuvable : impossible de convertir l'audio ou la vidéo.")
    args = {
        "gif": ["-vf", "fps=12,scale='min(640,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", "-an"],
        "webm": ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "0", "-crf", "32", "-c:a", "libopus"],
        "mp4": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart"],
        "mov": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac"],
        "mkv": ["-c:v", "libx264", "-preset", "fast", "-crf", "23", "-c:a", "aac"],
        "avi": ["-c:v", "mpeg4", "-q:v", "4", "-c:a", "libmp3lame"],
        "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
        "wav": ["-vn", "-c:a", "pcm_s16le"],
        "flac": ["-vn", "-c:a", "flac"],
        "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "5"],
        "m4a": ["-vn", "-c:a", "aac", "-b:a", "192k"],
    }[target]
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0  # pas de console qui clignote
    total = _duration(exe, src, flags)
    cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", str(src), *args, str(dst)]
    # stderr jeté : un tuyau non lu bloquerait ffmpeg une fois plein
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace", creationflags=flags) as proc:
        for line in proc.stdout:  # lignes « out_time_us=12345678 » envoyées par -progress
            if total and line.startswith("out_time_us=") and line[12:].strip().isdigit():
                progress(min(int(line[12:]) / 1e6 / total, 1.0))
    if proc.returncode != 0:
        dst.unlink(missing_ok=True)
        raise ConversionError("Fichier audio/vidéo illisible ou endommagé.")
    progress(1.0)


def _duration(exe, src, flags):
    """Durée en secondes lue dans l'en-tête affiché par « ffmpeg -i » (None si inconnue)."""
    r = subprocess.run([exe, "-hide_banner", "-i", str(src)], capture_output=True, text=True, errors="replace", creationflags=flags)
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else None


# --- données ------------------------------------------------------------------------------------------------

def _data(src, dst, target):
    rows = {"csv": _read_csv, "json": _read_json, "xlsx": _read_xlsx}[ext_of(src.name)](src)
    {"csv": _write_csv, "json": _write_json, "xlsx": _write_xlsx}[target](rows, dst)


def _read_csv(src):
    raw = src.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return [dict(r) for r in csv.DictReader(text.splitlines(), dialect=dialect)]


def _read_json(src):
    try:
        data = json.loads(src.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        raise ConversionError("JSON invalide.") from e
    if isinstance(data, dict):  # un seul objet, ou {"clé": [ ... ]}
        lists = [v for v in data.values() if isinstance(v, list)]
        data = lists[0] if len(lists) == 1 else [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ConversionError("Le JSON doit être une liste d'objets pour devenir un tableau.")
    return data


def _read_xlsx(src):
    from openpyxl import load_workbook
    try:
        ws = load_workbook(src, read_only=True, data_only=True).worksheets[0]
    except Exception as e:
        raise ConversionError("Classeur Excel illisible.") from e
    it = ws.iter_rows(values_only=True)
    header = [str(h) if h is not None else f"colonne_{i + 1}" for i, h in enumerate(next(it, []))]
    return [dict(zip(header, r)) for r in it if any(v is not None for v in r)]


def _columns(rows):
    cols = {}
    for r in rows:
        cols.update(dict.fromkeys(r))
    return list(cols)


def _cell(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v


def _write_csv(rows, dst):
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:  # BOM : Excel lit les accents
        w = csv.DictWriter(f, fieldnames=_columns(rows))
        w.writeheader()
        w.writerows({k: _cell(v) for k, v in r.items()} for r in rows)


def _write_json(rows, dst):
    dst.write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _write_xlsx(rows, dst):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    cols = _columns(rows)
    ws.append(cols)
    for r in rows:
        ws.append([_cell(r.get(c)) for c in cols])
    wb.save(dst)
