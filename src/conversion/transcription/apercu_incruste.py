import conversion
from conversion import allegement, media, transcription


def apercu_incruste(source, ligne, style):
    """L'image de la vidéo au milieu de cette ligne, avec le texte dessiné comme il le sera dans la vidéo."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de créer cette vidéo.")
    # ffmpeg remet les temps à zéro là où il commence à lire : la ligne y commence aussi
    with transcription._filtre_incruste(exe, source, [{**ligne, "debut": 0, "fin": 10}], style) as filtre:
        return allegement._vue_video(exe, source, (ligne["debut"] + ligne["fin"]) / 2, filtre)
