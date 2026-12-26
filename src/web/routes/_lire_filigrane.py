import conversion
import web
from conversion import filigrane


def _lire_filigrane(d):
    """Réglages du filigrane envoyés par la page, vérifiés : {texte ou logo, position, opacite, taille}. logo : l'id d'une
    image reçue. Une erreur claire s'ils ne vont pas."""
    texte, logo, position, opacite, taille = (d.get(c) for c in ("texte", "logo", "position", "opacite", "taille"))
    if (position not in filigrane.POSITIONS or type(opacite) is not int or not 5 <= opacite <= 100
            or type(taille) is not int or not 2 <= taille <= 20 or not isinstance(texte, str | None)):
        raise conversion.ErreurConversion("Demande illisible.")
    if logo is not None:
        recu = web.TACHES.get(logo) if isinstance(logo, str) else None
        if not recu or recu["status"] != "recu" or recu["page"] != "logo":
            raise conversion.ErreurConversion("Le logo n'est plus là : choisissez-le à nouveau.")
        texte, logo = None, recu["out"]
    else:
        texte = " ".join((texte or "").split())
        if not texte:
            raise conversion.ErreurConversion("Écrivez le texte du filigrane.")
        if len(texte) > 100:
            raise conversion.ErreurConversion("Texte trop long : 100 caractères au plus.")
    return {"texte": texte, "logo": logo, "position": position, "opacite": opacite, "taille": taille}
