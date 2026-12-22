"""Compare le processeur et les cartes graphiques de ce PC sur une vraie vidéo (vitesse, taille, qualité VMAF),
pour aligner les niveaux de qualité de conversion/media/__init__.py :
    python outils/essayer_carte.py film.mp4 [début en secondes]"""
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from conversion import media  # noqa: E402

EXE, DUREE = media.ffmpeg_exe(), "5"


def ffmpeg(*options):
    return subprocess.run([EXE, "-hide_banner", *options], capture_output=True, text=True, errors="replace")


film, debut = str(Path(sys.argv[1]).resolve()), sys.argv[2] if len(sys.argv) > 2 else "0"
with tempfile.TemporaryDirectory() as dossier:
    extrait, sortie = str(Path(dossier) / "extrait.mkv"), str(Path(dossier) / "sortie.mkv")
    # extrait de référence sans perte : chaque essai part des mêmes images
    r = ffmpeg("-y", "-ss", debut, "-t", DUREE, "-i", film, "-map", "0:v:0", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0",
               "-pix_fmt", "yuv420p", extrait)
    if r.returncode:
        sys.exit(f"Vidéo illisible : {r.stderr[-400:]}")
    print(f"{'encodeur':<12}{'niveau':<12}{'temps':>8}{'taille':>11}{'VMAF':>7}")
    for encodeurs in (media.PROCESSEUR, *media.CARTES):
        for codec in ("h264", "h265", "av1"):
            for niveau in encodeurs[codec][1]:
                options = media._options(encodeurs[codec], niveau)
                t = time.perf_counter()
                r = ffmpeg("-loglevel", "error", "-y", "-i", extrait, *options, "-pix_fmt", "yuv420p" if encodeurs is media.PROCESSEUR else "nv12", sortie)
                t = time.perf_counter() - t
                if r.returncode:
                    print(f"{options[1]:<12}ne marche pas : {r.stderr.strip().splitlines()[0][:150] if r.stderr.strip() else r.returncode}", flush=True)
                    break
                note = re.search(r"VMAF score: ([\d.]+)", ffmpeg("-i", sortie, "-i", extrait, "-lavfi",
                                 "libvmaf=n_threads=4:n_subsample=5", "-f", "null", "-").stderr)
                print(f"{options[1]:<12}{niveau:<12}{t:>6.1f} s{Path(sortie).stat().st_size / 1e6:>8.1f} Mo"
                      f"{float(note[1]) if note else 0:>7.1f}", flush=True)
