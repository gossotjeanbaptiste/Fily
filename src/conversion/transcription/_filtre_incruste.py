import contextlib
import uuid

import conversion
from conversion import media, transcription


@contextlib.contextmanager
def _filtre_incruste(exe, source, lignes, style):
    """Le temps d'un with, le filtre ffmpeg qui dessine ces lignes dans l'image de source. Son fichier est à côté de source, où
    ffmpeg est lancé, sous un nom sans rien à échapper."""
    entete = media._entete(exe, source)
    pistes = media.pistes(exe, source, entete)
    image = next((p for p in pistes if p["index"] == media._meilleure(pistes, "video")), None)
    if not image or not image["largeur"]:
        raise conversion.ErreurConversion("Ce fichier n'a pas d'image où écrire les sous-titres.")
    ass = source.with_name(f"{uuid.uuid4().hex}.ass")
    try:
        ass.write_text(transcription._ecrire_ass(lignes, media._taille_affichee(entete, image), style), encoding="utf-8")
        yield f"scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1,ass={ass.name}"   # pixels carrés d'abord, sinon les lettres s'étirent
    finally:
        ass.unlink(missing_ok=True)
