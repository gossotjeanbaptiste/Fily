import shutil


def ffmpeg_exe():
    """Chemin de ffmpeg : celui embarqué par imageio-ffmpeg, sinon celui du PATH (None si aucun)."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")
