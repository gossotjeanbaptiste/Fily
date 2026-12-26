import math

import conversion
from conversion import pdf


def _signature_valide(s):
    """Vrai pour {image, x, y, l, h, tour} : une image lisible, dans un rectangle qui tient dans la page (en parts de celle-ci)."""
    if not isinstance(s, dict) or type(s.get("tour")) is not int or s["tour"] not in (0, 90, 180, 270):
        return False
    x, y, l, h = parts = [s.get(c) for c in "xylh"]  # noqa: E741
    if not all(type(n) in (int, float) and math.isfinite(n) and 0 <= n <= 1 for n in parts) or not l or not h or x + l > 1.001 or y + h > 1.001:
        return False
    try:
        pdf.lire_signature(s.get("image"))
        return True
    except conversion.ErreurConversion:
        return False
