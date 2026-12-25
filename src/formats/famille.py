import formats


def famille(ext):
    """Famille d'une extension (image, audio, video, data, document, email, bureautique, pdf, modele3d, impression, soustitres, archive, unreal) ou None si Fily ne la prend pas en charge."""
    return next((f for f, exts in formats.ENTREES.items() if ext in exts), None)
