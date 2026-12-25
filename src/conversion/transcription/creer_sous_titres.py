import conversion
import formats
from conversion import allegement, media, transcription


def creer_sous_titres(source, dossier, progression, lignes, cible, langue):
    """Fichier fait des lignes corrigées : srt, vtt, txt, ou la vidéo avec une piste de sous-titres en plus, à activer dans le
    lecteur (image et son copiés sans perte). Renvoie le chemin produit."""
    if cible != "video":
        sortie = dossier / f"resultat.{cible}"
        sortie.write_text(transcription._ecrire(lignes, cible), encoding="utf-8")
        return sortie
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de créer cette vidéo.")
    ext = formats.extension(source.name)
    ext = ext if ext in transcription.AVEC_PISTE else "mkv"
    (dossier / "ajout.srt").write_text(transcription._ecrire(lignes, "srt"), encoding="utf-8")
    entete = media._entete(exe, source)
    rang = sum(p["genre"] == "sous_titre" for p in media.pistes(exe, source, entete))   # la nouvelle se range après celles d'origine
    sortie = dossier / f"resultat.{ext}"
    detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name,
                            "-i", str((dossier / "ajout.srt").resolve()), "-map", "0:v", "-map", "0:a?", "-map", "0:s?", "-map", "1:0", "-c", "copy",
                            f"-c:s:{rang}", transcription.AVEC_PISTE[ext], f"-metadata:s:s:{rang}", f"language={transcription.LANGUES.get(langue, 'und')}",
                            f"-metadata:s:s:{rang}", "title=Sous-titres Fily", *(["-movflags", "+faststart"] if ext in ("mp4", "mov") else []),
                            str(sortie.resolve())], source, allegement._duree(exe, source, entete), progression)
    if detail:
        raise media._echec(detail)
    return sortie
