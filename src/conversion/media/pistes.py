import re

from conversion import media

FLUX = re.compile(r"^\s*Stream #0:(\d+)(?:\[0x[0-9a-f]+\])?(?:\((\w+)\))?: (Video|Audio|Subtitle): (.*)$")
META = re.compile(r"^\s{4,}(title|BPS(?:-\w+)?|handler_name)\s*:\s*(.*)$", re.I)
CANAUX = {"mono": 1, "stereo": 2, "2.1": 3, "3.0": 3, "quad": 4, "4.0": 4, "4.1": 5, "5.0": 5, "5.1": 6, "6.0": 6,
          "6.1": 7, "7.0": 7, "7.1": 8}
SOUS_TITRES_IMAGES = {"hdmv_pgs_subtitle", "dvd_subtitle", "dvb_subtitle", "xsub", "dvb_teletext"}


def pistes(exe, source, entete=None):
    """Pistes vidéo, audio et sous-titres d'un fichier, lues dans l'en-tête affiché par « ffmpeg -i ».
    Chaque piste : index (numéro du flux pour -map), genre, codec, langue, titre, defaut, forcee, et selon le genre
    largeur, hauteur, ips, pixels (vidéo), canaux, frequence (audio), image (sous-titre dessiné, pas du texte), debit (kb/s).
    entete : déjà lu (media._entete)."""
    entete = entete if entete is not None else media._entete(exe, source)
    liste = []
    for ligne in entete.splitlines():
        m = FLUX.match(ligne)
        if m:
            index, langue, genre, reste = int(m[1]), m[2], m[3], m[4]
            if genre == "Video" and "(attached pic)" in reste:   # pochette d'album : pas une vraie piste
                continue
            debit = re.search(r"(\d+) kb/s", reste)
            p = {"index": index, "genre": {"Video": "video", "Audio": "audio", "Subtitle": "sous_titre"}[genre],
                 "codec": re.match(r"([\w-]+)", reste)[1], "langue": None if langue in (None, "und") else langue,
                 "titre": None, "defaut": "(default)" in reste, "forcee": "(forced)" in reste,
                 "debit": int(debit[1]) if debit else None}
            if genre == "Video":
                taille = re.search(r"\b(\d{2,5})x(\d{2,5})\b", reste)
                ips = re.search(r"([\d.]+) fps", reste)
                pixels = re.search(r"\b(yuvj?\d{3}p\w*)", reste)
                p.update(pixels=pixels[1] if pixels else None, largeur=int(taille[1]) if taille else 0, hauteur=int(taille[2]) if taille else 0,
                         ips=float(ips[1]) if ips else None)
            elif genre == "Audio":
                hz = re.search(r"(\d+) Hz", reste)
                n = re.search(r"(\d+) channels", reste)
                disposition = next((c for c in reste.replace("(", ",").split(",") if c.strip() in CANAUX), None)
                p.update(frequence=int(hz[1]) if hz else None,
                         canaux=int(n[1]) if n else CANAUX.get((disposition or "").strip(), 0))
            else:
                p["image"] = p["codec"] in SOUS_TITRES_IMAGES
            liste.append(p)
        elif liste and (m := META.match(ligne)):
            cle, valeur = m[1].lower(), m[2].strip()
            if cle == "title" and valeur:
                liste[-1]["titre"] = valeur
            elif cle.startswith("bps") and valeur.isdigit() and not liste[-1]["debit"]:   # MKV : débit dans le tag BPS
                liste[-1]["debit"] = round(int(valeur) / 1000)
        elif ligne.startswith("Input #1") or ligne.startswith("Output #"):
            break
    return liste
