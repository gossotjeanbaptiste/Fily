import re

import conversion
import formats
from conversion import allegement, media


def alleger_son(source, dossier, progression, poids, acceptes, cote=None, reduire=True):
    """(fichier, bilan) : le débit le plus haut qui tient dans poids, sans dépasser celui d'origine. La pochette de l'album
    est gardée si elle tient aussi."""
    exe, ext = media.ffmpeg_exe(), formats.extension(source.name)
    bilan = allegement._bilan("son", ext, debit=None, pochette_retiree=False)
    if ext in acceptes and source.stat().st_size <= poids:
        return source, bilan
    entete = media._entete(exe, source)
    pistes, total = media.pistes(exe, source, entete), allegement._duree(exe, source, entete)
    cible = ext if ext in acceptes else acceptes[0]
    choix = media._defaut(pistes, cible)
    carte, _ = media._carte(pistes, choix, cible, source.name)
    piste = next(p for p in pistes if p["index"] == choix["audio"][0])
    sans_perte = piste["codec"].startswith("pcm") or piste["codec"] in ("flac", "alac")
    plafond = min(poids * 8 * 0.985 / total / 1000, 320 if sans_perte or not piste["debit"] else max(32, piste["debit"]))
    essais = [(d, False) for d in allegement.DEBITS_SON if d <= plafond]
    pochette = re.search(r"Stream #0:(\d+).*\(attached pic\)", entete)
    if pochette and cible in media.AVEC_POCHETTE and essais:
        essais.insert(0, (essais[0][0], True))
    sortie = dossier / f"{source.stem}-allege.{cible}"
    # un Ogg range titre, artiste et album avec la piste
    titres = ["-map_metadata", "0", "-map_metadata", "0:s:a"] if "Input #0, ogg" in entete else []
    codec = {"mp3": ["-c:a", "libmp3lame", "-id3v2_version", "3"], "m4a": ["-c:a", "aac", "-movflags", "+faststart"], "ogg": ["-c:a", "libvorbis"]}[cible]
    for debit, avec in essais:
        image = ["-map", f"0:{pochette[1]}", "-c:v", "copy", "-disposition:v", "attached_pic"] if avec else []
        detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name, *carte, *image, *titres,
                                *codec, "-b:a", f"{debit}k", *(["-ac", "1"] if debit < 64 else ["-ac", "2"] if piste["canaux"] > 2 else []),
                                str(sortie.resolve())], source, total, progression)
        if detail and not avec:
            raise media._echec(detail)
        if not detail and sortie.stat().st_size <= poids:
            # ffmpeg baisse de lui-même un débit trop haut pour un son de basse qualité
            bilan.update(format=cible, debit=min(debit, round(sortie.stat().st_size * 8 / total / 1000)), intacte=False, pochette_retiree=bool(pochette) and not avec)
            return sortie, bilan
    raise allegement._impossible(poids, "le son", "Augmentez le poids maximum.")
