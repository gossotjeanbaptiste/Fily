import ctypes
import functools


@functools.cache
def _de_windows():
    """« fr » si Windows est affiché en français, « en » sinon (la langue d'affichage, pas le format des dates)."""
    try:
        return "fr" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0C else "en"
    except AttributeError:   # pas Windows
        return "en"
