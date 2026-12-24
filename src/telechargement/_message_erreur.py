import conversion

MESSAGES = [  # (morceaux du message de yt-dlp, en minuscules ; message pour l'utilisateur), dans l'ordre de priorité
    (("no space left",), conversion.DISQUE_PLEIN),
    (("[drm]", "drm protect"),   # Spotify… : yt-dlp refuse ces sites exprès
     "Ce site protège ses fichiers contre la copie (DRM) : Fily ne peut pas les récupérer."),
    (("private video", "video is private"), "Cette vidéo est privée."),
    (("sign in", "log in", "login", "cookies", "age-restricted", "confirm your age"),
     "Ce contenu demande une connexion au site : Fily ne peut pas le récupérer."),
    (("unsupported url",), "Ce site n'est pas pris en charge."),
    (("requested format is not available",), "Cette qualité n'est plus disponible : choisissez-en une autre."),
    (("not available in your country", "geo restrict"), "Ce contenu n'est pas disponible dans votre pays."),
    (("unavailable", "404", "does not exist", "removed"), "Contenu introuvable ou supprimé."),
    (("403", "forbidden", "429", "too many requests"), "Le site a refusé le téléchargement pour le moment : réessayez."),
    (("getaddrinfo", "timed out", "unable to download", "connection", "network"),
     "Pas de connexion Internet, ou le site ne répond pas."),
]


def _message_erreur(sortie):
    """Erreur de yt-dlp traduite en français, à partir de ses dernières lignes."""
    erreurs = " ".join(l for l in sortie.splitlines() if l.startswith("ERROR")).lower() or sortie.lower()
    return next((m for cles, m in MESSAGES if any(c in erreurs for c in cles)), "Téléchargement impossible depuis ce lien.")
