import conversion
import formats
import parametres
from conversion import allegement, images, media

CODECS = {"webm": ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1", "-tile-columns", "2"]}
H264 = ["-c:v", "libx264", "-preset", media.PRESET_H264]
COPIABLES = {"webm": {"vp8", "vp9", "av1"}}   # sans réencodage ; ailleurs, le H.264 en 8 bits, que tout lit


def alleger_video(source, dossier, progression, poids, acceptes, cote=None, reduire=True, sons=()):
    """(fichier, bilan) : le débit est calculé pour tenir dans poids, et l'encodage se fait en deux passes pour viser juste.
    reduire : droit de baisser les dimensions quand le débit serait trop faible pour elles. sons : formats de son acceptés, pour un MP4 qui ne
    contient que du son."""
    exe, ext = media.ffmpeg_exe(), formats.extension(source.name)
    entete = media._entete(exe, source)
    pistes, total = media.pistes(exe, source, entete), allegement._duree(exe, source, entete)
    piste = next((p for p in pistes if p["index"] == media._meilleure(pistes, "video")), None)
    if not piste:
        conforme = ext in acceptes and source.stat().st_size <= poids
        if not conforme and not sons:
            raise conversion.ErreurConversion("Cette vidéo ne contient que du son : cochez au moins un format de son.")
        return allegement.alleger_son(source, dossier, progression, poids, [ext] if conforme else sons)
    avant, octets = allegement._vue_video(exe, source, total / 3), source.stat().st_size
    bilan = allegement._bilan("video", ext, apercu=True, avant=avant.size, apres=avant.size, debit=None)
    if ext in acceptes and octets <= poids and max(avant.size) <= (cote or max(avant.size)):
        images._poser_apercus(dossier, avant, avant)
        return source, bilan

    cible = ext if ext in acceptes else acceptes[0]
    choix = media._defaut(pistes, cible)
    carte, _ = media._carte(pistes, choix, cible, source.name)
    budget = poids * 8 * 0.97 / total   # 3 % pour l'enveloppe du fichier
    son = int(min(128_000, max(24_000, budget * 0.12))) if choix["audio"] else 0
    # inutile de dépasser la source ; le H.264 demande plus de débit qu'un codec récent
    efficace = 1.6 if piste["codec"] in ("hevc", "av1", "vp9") and cible != "webm" else 1
    origine = octets * 8 / total * efficace
    debit = min(budget - son, origine)
    pixels = avant.size[0] * avant.size[1] * (piste["ips"] or 30)   # par seconde
    # un écran filmé se contente de très peu : le débit d'origine compte autant que la règle générale
    correct, minimum = (min(regle, origine / pixels * part) for regle, part in ((allegement.BITS_CORRECTS, 0.6), (allegement.BITS_MINIMUM, 0.25)))
    echelle = min(1, (cote or max(avant.size)) / max(avant.size))
    if reduire and debit > 0:
        echelle = min(echelle, (debit / pixels / correct) ** 0.5)
    if debit < 20_000 or max(avant.size) * echelle < min(160, max(avant.size)) or debit / (pixels * echelle ** 2) < minimum * 0.99:
        raise allegement._impossible(poids, "la vidéo", "Augmentez le poids maximum, ou raccourcissez-la." if reduire else "Autorisez la réduction des dimensions.")

    sortie = dossier / f"{source.stem}-allege.{cible}"
    debut = [exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", source.name]
    fils = ["-threads", str(n)] if (n := parametres.coeurs()) else []
    audio = [*media.ARGUMENTS[cible], *(["-b:a", str(son), "-ac", "2" if son >= 48_000 else "1"] if son else [])]
    copiable = piste["codec"] in COPIABLES.get(cible, {"h264"}) and piste["pixels"] in ("yuv420p", "yuvj420p")
    fait = False
    if copiable and echelle == 1 and octets <= poids:   # seul le format change : l'image reste intacte
        fait = not media._lancer([*debut, *carte, "-c:v", "copy", *audio, str(sortie.resolve())], source, total, progression) and sortie.stat().st_size <= poids
    if not fait:
        video = ["-vf", f"scale=max(2\\,trunc(iw*{echelle:.5f}/2)*2):max(2\\,trunc(ih*{echelle:.5f}/2)*2)", *CODECS.get(cible, H264),
                 "-pix_fmt", "yuv420p", "-passlogfile", "passe", *fils]
        detail = media._lancer([*debut, "-map", f"0:{piste['index']}", *video, "-b:v", str(int(debit)), "-pass", "1", "-an", "-sn", "-f", "null", "-"],
                               source, total, lambda p: progression(p and p / 2))
        for _ in range(4):   # la mesure de la première passe sert à tous les essais
            detail = detail or media._lancer([*debut, *carte, *video, "-b:v", str(int(debit)), "-pass", "2", *audio, str(sortie.resolve())],
                                             source, total, lambda p: progression(p and 0.5 + p / 2))
            if detail:
                raise media._echec(detail)
            if sortie.stat().st_size <= poids:
                break
            debit *= poids / sortie.stat().st_size * 0.96
        else:
            raise allegement._impossible(poids, "la vidéo", "Augmentez le poids maximum, ou raccourcissez-la.")
        for fin in ("log", "log.mbtree"):   # les mesures de ffmpeg, jamais une vidéo nommée « passeport »
            for reste in source.parent.glob(f"passe-*.{fin}"):
                reste.unlink(missing_ok=True)
        bilan["debit"] = round(debit / 1000)
    apres = allegement._vue_video(exe, sortie, total / 3)
    images._poser_apercus(dossier, avant, apres)
    bilan.update(format=cible, apres=apres.size, intacte=False)
    return sortie, bilan
