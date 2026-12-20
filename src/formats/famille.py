import formats


def famille(ext):
    """Famille d'une extension (image, audio, video, data, document, email, pdf, unreal) ou None si Fily ne la prend pas en charge."""
    return next((f for f, exts in formats.ENTREES.items() if ext in exts), None)
