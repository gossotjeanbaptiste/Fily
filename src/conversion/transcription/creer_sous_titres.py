import conversion
import formats
from conversion import allegement, media, transcription


def creer_sous_titres(source, dossier, progression, lignes, cible, langue, style=None):
    """Fichier fait des lignes corrigées : srt, vtt, txt, ou la vidéo avec une piste de sous-titres en plus, à activer dans le
    lecteur (image et son copiés sans perte), ou incruste : un MP4 réencodé où le texte est dessiné (style : voir _ecrire_ass).
    Renvoie le chemin produit."""
    if cible in ("srt", "vtt", "txt"):
        sortie = dossier / f"resultat.{cible}"
        sortie.write_text(transcription._ecrire(lignes, cible), encoding="utf-8")
        return sortie
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de créer cette vidéo.")
    if cible == "incruste":
        sortie = dossier / "resultat.mp4"   # lu partout, réseaux sociaux compris
        with transcription._filtre_incruste(exe, source, lignes, style) as filtre:
            media.convertir_media(source, sortie, "mp4", progression, filtre=filtre)
        return sortie
    ext = formats.extension(source.name)
    ext = ext if ext in transcription.AVEC_PISTE else "mkv"
    # ffmpeg perd le compte après 35 min sans sous-titre dans un MP4 ou un MOV, et décale tous les suivants : un sous-titre
    # invisible (espace sans largeur) coupe les longs silences
    reperes, fin = [], 0
    for ligne in lignes:
        while ligne["debut"] - fin > 1800:
            fin += 1800
            reperes.append({"debut": fin - 0.01, "fin": fin, "texte": "\u200b"})
        reperes.append(ligne)
        fin = max(fin, ligne["fin"])
    (dossier / "ajout.srt").write_text(transcription._ecrire(reperes, "srt"), encoding="utf-8")
    entete = media._entete(exe, source)
    rang = sum(p["genre"] == "sous_titre" for p in media.pistes(exe, source, entete))   # la nouvelle se range après celles d'origine
    sortie = dossier / f"resultat.{ext}"
    code = transcription.LANGUES.get(langue, "und")
    code = media.LANGUE_MOV.get(code, code) if ext == "mov" else code
    detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name,
                            "-i", str((dossier / "ajout.srt").resolve()), "-map", "0:v", "-map", "0:a?", "-map", "0:s?", "-map", "1:0", "-c", "copy",
                            f"-c:s:{rang}", transcription.AVEC_PISTE[ext], f"-metadata:s:s:{rang}", f"language={code}",
                            f"-metadata:s:s:{rang}", "title=Sous-titres Fily", *(["-movflags", "+faststart"] if ext in ("mp4", "mov") else []),
                            str(sortie.resolve())], source, allegement._duree(exe, source, entete), progression)
    if detail:
        raise media._echec(detail)
    return sortie
