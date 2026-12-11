import re

import conversion

# MOV n'écrit que les codes de langue de l'ancienne table Mac : « fra » oui, « fre » non ; « ger » oui, « deu » non
# shortcut: seules les langues courantes sont traduites, compléter si une autre langue se perd en MOV
LANGUE_MOV = {"fre": "fra", "deu": "ger", "nld": "dut", "ell": "gre", "isl": "ice", "zho": "chi"}
from conversion import media


def _carte(pistes, choix, cible, nom_source):
    """Options ffmpeg pour les pistes choisies : -map de chaque piste, format des sous-titres selon la sortie,
    piste audio par défaut, et filtre d'incrustation. Tout choix impossible est refusé avec un message clair.
    nom_source : nom du fichier dans son dossier (ffmpeg y est lancé), pour le filtre d'incrustation."""
    par_index = {p["index"]: p for p in pistes}
    possible = media._possible(pistes, cible)

    def piste(i, genre):
        if type(i) is not int or par_index.get(i, {}).get("genre") != genre:
            raise conversion.ErreurConversion("Piste choisie introuvable dans ce fichier.")
        return par_index[i]

    video, audio = choix.get("video"), list(dict.fromkeys(choix.get("audio") or []))
    sous_titres, incruster = list(dict.fromkeys(choix.get("sous_titres") or [])), choix.get("incruster")
    args = []
    if possible["video"]:
        if video is None:
            video = media._meilleure(pistes, "video")
        if video is None:
            raise conversion.ErreurConversion("Ce fichier n'a pas de piste vidéo.")
        args += ["-map", f"0:{piste(video, 'video')['index']}"]
    if possible["audio_max"] is not None and len(audio) > possible["audio_max"]:
        raise conversion.ErreurConversion(
            "Le GIF n'a pas de son." if possible["audio_max"] == 0 else
            f"Une seule piste audio possible en {cible.upper()} : gardez-en une, ou choisissez MKV.")
    if not possible["video"] and not audio:
        raise conversion.ErreurConversion("Ce fichier n'a pas de piste audio.")
    for i in audio:
        args += ["-map", f"0:{piste(i, 'audio')['index']}"]
    for j, i in enumerate(audio):
        args += [f"-disposition:a:{j}", "default" if j == 0 else "0"]   # la première choisie se lit d'abord
        if cible == "mov" and par_index[i].get("langue") in LANGUE_MOV:
            args += [f"-metadata:s:a:{j}", f"language={LANGUE_MOV[par_index[i]['langue']]}"]
    for j, i in enumerate(sous_titres):
        p = piste(i, "sous_titre")
        if i not in possible["sous_titres"]:
            raise conversion.ErreurConversion(
                "Ce sous-titre est dessiné (Blu-ray, DVD) : il ne reste une piste qu'en MKV." if p["image"]
                else f"Le {cible.upper()} ne garde pas de sous-titres en pistes : incrustez-en un, ou choisissez MKV.")
        args += ["-map", f"0:{i}"]
        if cible in ("mp4", "mov"):
            args += [f"-c:s:{j}", "mov_text"]
        elif cible == "webm":
            args += [f"-c:s:{j}", "webvtt"]
        else:   # MKV : ASS et sous-titres dessinés tels quels, le reste en SRT
            args += [f"-c:s:{j}", "copy" if p["image"] or p["codec"] in ("ass", "ssa", "subrip") else "srt"]
        args += [f"-disposition:s:{j}", "forced" if p["forcee"] else "0"]
        if cible == "mov" and p.get("langue") in LANGUE_MOV:
            args += [f"-metadata:s:s:{j}", f"language={LANGUE_MOV[p['langue']]}"]
    if incruster is not None:
        piste(incruster, "sous_titre")
        if incruster not in possible["incruster"]:
            raise conversion.ErreurConversion("Ce sous-titre est dessiné (Blu-ray, DVD) : il ne peut pas encore être incrusté.")
        if not re.fullmatch(r"[\w.-]+", nom_source):   # le nom entre dans la syntaxe des filtres de ffmpeg
            raise conversion.ErreurConversion("Nom de fichier inattendu pour l'incrustation.")
        rang = [p["index"] for p in pistes if p["genre"] == "sous_titre"].index(incruster)
        return args, f"subtitles={nom_source}:si={rang}"
    return args, None
