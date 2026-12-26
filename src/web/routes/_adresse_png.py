import base64
import io


def _adresse_png(image):
    """L'image en adresse « data: », que la page affiche et renvoie telle quelle."""
    octets = io.BytesIO()
    image.save(octets, "PNG")
    return f"data:image/png;base64,{base64.b64encode(octets.getvalue()).decode()}"
