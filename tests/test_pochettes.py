"""Musiques : la pochette et les titres (titre, artiste, album) passent d'un format à l'autre."""
import subprocess

import pytest
from PIL import Image

from conversion import convertir, media

TITRES = ["-metadata", "title=Été", "-metadata", "artist=Zoé", "-metadata", "album=Départ"]
POCHETTE = ["-map", "0", "-map", "1", "-c:v", "copy", "-disposition:v", "attached_pic"]


def _musique(dossier, nom, image=None):
    """Une seconde de son avec ses titres, et sa pochette si image est donnée (« jpg », « webp »)."""
    if image:
        Image.linear_gradient("L").convert("RGB").save(dossier / f"pochette.{image}")
    subprocess.run([media.ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=1",
                    *(["-i", str(dossier / f"pochette.{image}"), *POCHETTE] if image else []), *TITRES, str(dossier / nom)], check=True)
    return dossier / nom


def _lire(chemin):
    entete = media._entete(media.ffmpeg_exe(), chemin)
    return all(t in entete for t in ("Été", "Zoé", "Départ")), "(attached pic)" in entete


@pytest.mark.parametrize("source, cible, pochette", [
    ("flac", "mp3", True), ("flac", "m4a", True), ("mp3", "flac", True), ("mp3", "m4a", True), ("m4a", "mp3", True),
    ("flac", "ogg", False), ("flac", "wav", False)])   # OGG et WAV : ffmpeg ne sait pas y ranger une image
def test_pochette_et_titres_gardes(tmp_path, source, cible, pochette):
    musique = _musique(tmp_path, f"morceau.{source}", "jpg")
    assert _lire(musique) == (True, True)
    sortie = convertir(musique, cible, tmp_path)
    assert _lire(sortie) == (True, pochette)
    if cible == "mp3":
        assert sortie.read_bytes().startswith(b"ID3\x03")   # la version dont Windows montre la pochette


@pytest.mark.parametrize("source", ["ogg", "opus"])
@pytest.mark.parametrize("cible", ["mp3", "m4a", "flac", "wav"])
def test_titres_d_un_ogg_gardes(tmp_path, source, cible):
    assert _lire(convertir(_musique(tmp_path, f"morceau.{source}"), cible, tmp_path)) == (True, False)


def test_pochette_refusee_par_la_sortie(tmp_path):
    """Une pochette WEBP ne va pas dans un M4A : le son est converti sans elle, au lieu d'échouer."""
    musique = _musique(tmp_path, "morceau.flac", "webp")
    assert _lire(musique) == (True, True)
    assert _lire(convertir(musique, "m4a", tmp_path)) == (True, False)


def test_le_son_d_une_video_n_a_pas_de_pochette(tmp_path):
    video = tmp_path / "film.mp4"
    subprocess.run([media.ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=64x48:rate=10:duration=1",
                    "-f", "lavfi", "-i", "sine=duration=1", *TITRES, str(video)], check=True)
    assert _lire(convertir(video, "mp3", tmp_path)) == (True, False)
