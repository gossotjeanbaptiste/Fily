import conversion
import parametres
from conversion import media


def assembler_media(dossier, progression, clips, cadrage, son):
    """Un MP4 fait de passages de vidéos mis bout à bout. clips : [{source, debut, fin, tour, place}], tous dans le même
    dossier ; cadrage : une clé de media.CADRAGES ; son : une clé de media.SONS. Renvoie le chemin produit."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible d'assembler ces vidéos.")
    lus = []
    for clip in clips:
        entete = media._entete(exe, clip["source"])
        pistes = media.pistes(exe, clip["source"], entete)
        choix = media._defaut(pistes, "mp4")
        image = next((p for p in pistes if p["index"] == choix["video"]), None)
        if not image or not image["largeur"]:
            raise conversion.ErreurConversion("Un des fichiers n'a pas d'image : seules des vidéos s'assemblent.")
        taille = media._taille_affichee(entete, image)
        lus.append({**clip, "video": image, "taille": taille[::-1] if clip["tour"] % 180 else taille, "audio": choix["audio"][:1] if son != "retirer" else []})

    # la plus grande image nécessaire, aux proportions demandées (celles de la première vidéo si on garde l'image entière)
    forme = media.CADRAGES[cadrage]
    rapport = forme or lus[0]["taille"][0] / lus[0]["taille"][1]
    largeur = max((min if forme else max)(l, h * rapport) for l, h in (c["taille"] for c in lus))
    largeur = min(largeur, *(max(max(c["taille"]) for c in lus) * r for r in (1, rapport)))   # sans dépasser le plus long côté d'origine
    taille = tuple(max(2, round(c / 2) * 2) for c in (largeur, largeur / rapport))
    ips = min(60, max(c["video"]["ips"] or 30 for c in lus))

    avec_son = any(c["audio"] for c in lus)
    entrees, filtres, morceaux = [], [], ""
    for i, c in enumerate(lus):
        entrees += ["-ss", f"{c['debut']:.3f}", "-t", f"{c['fin'] - c['debut']:.3f}", "-i", c["source"].name]
        filtres.append(f"[{i}:{c['video']['index']}]{media._filtre_clip(taille, ips, forme, c['tour'], c['place'])}[v{i}]")
        morceaux += f"[v{i}]"
        if avec_son:   # une vidéo muette reçoit du silence : toutes doivent avoir les mêmes pistes
            source = f"[{i}:{c['audio'][0]}]aresample=48000:async=1:first_pts=0{media.SONS[son]}" if c["audio"] else f"anullsrc=r=48000:cl=stereo,atrim=duration={c['fin'] - c['debut']:.3f}"
            filtres.append(f"{source},aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
            morceaux += f"[a{i}]"
    filtres.append(f"{morceaux}concat=n={len(lus)}:v=1:a={int(avec_son)}[v]{'[a]' if avec_son else ''}")

    sortie = dossier / "assemble.mp4"
    for essai in media._essais(None, "mp4", parametres.lire_parametres()):
        detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", *entrees, "-filter_complex", ";".join(filtres),
                                "-map", "[v]", *(["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if avec_son else []), *essai, "-movflags", "+faststart",
                                *(["-threads", str(n)] if (n := parametres.coeurs()) else []), str(sortie.resolve())],
                               lus[0]["source"], sum(c["fin"] - c["debut"] for c in lus), progression)
        if not detail:
            return sortie
    sortie.unlink(missing_ok=True)
    raise media._echec(detail)
