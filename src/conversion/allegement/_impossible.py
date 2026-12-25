import conversion


def _impossible(poids, quoi, conseil):
    """L'erreur à lever quand rien de correct ne tient dans poids octets."""
    limite = (f"{poids / 1e6:.3g} Mo" if poids >= 1e6 else f"{poids / 1e3:.3g} Ko").replace(".", ",")
    return conversion.ErreurConversion(f"Impossible de descendre sous {limite} sans trop abîmer {quoi}. {conseil}")
