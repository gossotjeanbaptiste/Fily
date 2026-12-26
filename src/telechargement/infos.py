import json
import subprocess
import time

import conversion
import langue
import telechargement
from conversion import media


def infos(url):
    """Ce que contient un lien, sans rien télécharger :
    - une vidéo ou un son : titre, durée, miniature, site, qualités réellement disponibles (hauteur et images par
      seconde possibles pour chacune, de la meilleure à la moins bonne) et formats proposés ;
    - une playlist (ou un album, un carrousel) : son titre et ses éléments (MAX_PLAYLIST au plus).
    Un lien vidéo qui porte aussi une playlist (&list=) ne donne que la vidéo."""
    exe = telechargement.yt_dlp_exe()
    if not exe:
        raise conversion.ErreurConversion("yt-dlp est introuvable : réinstallez Fily.")
    try:
        r = subprocess.run([str(exe), "--ignore-config", *telechargement.moteur_js(), "-J", "--flat-playlist", "--no-playlist",
                            "-I", f"1:{telechargement.MAX_PLAYLIST}", "--", url],  # grosse chaîne : pas tout lister
                           capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                           creationflags=media.SANS_FENETRE)
    except subprocess.TimeoutExpired:
        raise conversion.ErreurConversion("Le site ne répond pas.")
    if r.returncode != 0:
        raise conversion.ErreurConversion(telechargement._message_erreur(r.stderr))
    d = json.loads(r.stdout)
    if d.get("_type") == "playlist":
        elements = [{"url": e["url"], "title": e.get("title") or langue.message("Sans titre"), "duration": e.get("duration")}
                    for e in d.get("entries") or [] if str(e.get("url", "")).startswith(("http://", "https://"))]
        if not elements:
            raise conversion.ErreurConversion("Aucune vidéo trouvée dans cette liste. Pour une chaîne, collez le lien de son onglet Vidéos.")
        return {"playlist": d.get("title") or "Playlist", "entries": elements[:telechargement.MAX_PLAYLIST],
                "total": d.get("playlist_count") or len(elements)}
    telechargement.ANALYSES.pop(url, None)   # remis à la fin : la plus récente
    telechargement.ANALYSES[url] = (time.monotonic(), r.stdout)
    for vieux in list(telechargement.ANALYSES)[:-telechargement.MAX_ANALYSES]:
        telechargement.ANALYSES.pop(vieux, None)
    qualites = {}  # hauteur -> images par seconde disponibles (une vidéo 4K peut exister en 60 et en 30)
    for f in d.get("formats") or []:
        if f.get("height") and f.get("vcodec") != "none":
            qualites.setdefault(f["height"], set()).update([round(f["fps"])] if f.get("fps") else [])
    qualites = [{"height": h, "fps": sorted(qualites[h], reverse=True)} for h in sorted(qualites, reverse=True)]
    return {"title": d.get("title") or langue.message("Sans titre"), "duration": d.get("duration"), "thumbnail": d.get("thumbnail"),
            "site": d.get("extractor_key") or "", "qualities": qualites,
            "targets": (telechargement.VIDEO if qualites else []) + telechargement.AUDIO}
