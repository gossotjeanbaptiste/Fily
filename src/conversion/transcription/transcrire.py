import json

import conversion
from conversion import allegement, media, transcription


def transcrire(source, dossier, progression, langue, modele):
    """Écoute la piste son principale. Renvoie un fichier JSON : {langue, lignes: [{debut, fin, texte}]}. L'avancement compte
    le téléchargement du modèle, la première fois."""
    exe, ffmpeg = transcription.whisper_exe(), media.ffmpeg_exe()
    if not exe or not ffmpeg:
        raise conversion.ErreurConversion("La partie « Sous-titres automatiques » n'est pas installée.")
    entete = media._entete(ffmpeg, source)
    piste = media._meilleure(media.pistes(ffmpeg, source, entete), "audio")
    if piste is None:
        raise conversion.ErreurConversion("Cette vidéo n'a pas de son : il n'y a rien à écouter.")
    fichier, empreinte, taille = transcription.MODELES[modele]
    chemin = transcription.DOSSIER / fichier
    depart = 0 if chemin.exists() else 0.3
    conversion._recuperer_modele(chemin, transcription._DEPOT + fichier, empreinte,
                                 f"Le modèle qui écoute la voix ({taille}, une seule fois) n'a pas pu être récupéré.", lambda p: progression(p * depart))
    son = dossier / "son.wav"
    detail = media._lancer([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name, "-map", f"0:{piste}",
                            "-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(son.resolve())],
                           source, allegement._duree(ffmpeg, source, entete), lambda p: progression(depart + 0.03 * (p or 0)))
    if detail:
        raise media._echec(detail)
    avance = depart + 0.03

    def ecoute(p):   # None : une ligne sans pourcentage, l'occasion de s'arrêter si le fichier a été retiré
        nonlocal avance
        avance = avance if p is None else depart + 0.03 + (0.97 - depart) * p
        progression(avance)

    entendue, lignes = transcription._ecouter(exe, chemin, son, langue, ecoute)
    son.unlink()
    sortie = dossier / "transcription.json"
    sortie.write_text(json.dumps({"langue": entendue, "lignes": lignes}, ensure_ascii=False), encoding="utf-8")
    return sortie
