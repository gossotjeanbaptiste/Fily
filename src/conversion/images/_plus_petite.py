from PIL import Image

from conversion import images


def _plus_petite(im, encoder, estimer, formats, poids):
    """(format, qualité, octets) après avoir réduit les dimensions juste assez pour tenir dans poids, à une qualité
    moyenne ; None si l'image devrait devenir minuscule."""
    # shortcut: un site qui n'accepte que le PNG reçoit une image réduite, jamais une palette de 256 couleurs ; à ajouter si ça gêne
    f = next((f for f in images.QUALITES if f in formats), "png")
    qualite = images.QUALITES[f][1] if f in images.QUALITES else None
    echelle = min(1, images.COTE_MAX.get(f, max(im.size)) / max(im.size), (poids / estimer(f, qualite)) ** 0.5)
    while max(im.size) * echelle >= 32:
        taille = [max(1, int(c * echelle)) for c in im.size]
        octets = encoder(f, qualite, im.resize(taille, Image.Resampling.LANCZOS))
        if len(octets) <= poids:
            return f, qualite, octets
        echelle *= min(0.95, max(0.2, (poids / len(octets)) ** 0.5 * 0.97))   # le poids suit à peu près la surface
    return None
