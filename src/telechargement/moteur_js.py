import telechargement


def moteur_js():
    """Options de yt-dlp pour son moteur JavaScript (Deno) : YouTube cache ses adresses derrière des calculs en
    JavaScript. Vide s'il manque : yt-dlp fait alors sans, avec moins de formats."""
    deno = telechargement.deno_exe()
    return ["--js-runtimes", f"deno:{deno}"] if deno else []
