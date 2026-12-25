import conversion
from conversion import media


def convertir_sous_titres(source, sortie, progression=lambda fraction: None):
    """SRT, VTT, ASS ou SSA vers le format de sortie : textes, temps, italique et gras sont gardés ; les styles d'un ASS
    (polices, couleurs) n'existent pas en SRT ni en VTT."""
    exe = media.ffmpeg_exe()
    if not exe:
        raise conversion.ErreurConversion("ffmpeg est introuvable : impossible de convertir ces sous-titres.")
    entree = source.with_name(f"utf8{source.suffix}")   # ffmpeg ne lit que l'UTF-8 ; beaucoup de SRT sont en Windows-1252
    entree.write_text(conversion._decoder(source.read_bytes()), encoding="utf-8")
    try:
        detail = media._lancer([exe, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1", "-y", "-i", entree.name,
                                str(sortie.resolve())], entree, None, progression)
    finally:
        entree.unlink()
    if detail:
        raise conversion.ErreurConversion("Ces sous-titres sont abîmés : Fily ne peut pas les lire.")
