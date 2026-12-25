from conversion import images


def _meilleure_qualite(encoder, estimer, formats, poids):
    """(format, qualité, octets) du fichier le moins abîmé qui tient dans poids, sans toucher aux dimensions ; None si
    même la qualité la plus basse encore correcte est trop lourde. formats : du préféré au dernier recours.
    estimer prévoit un poids en un instant ; seul encoder, lent sur une grande photo, fait foi."""
    for f in formats:   # sans perte visible : le premier format qui passe
        qualite = images.QUALITES[f][2] if f in images.QUALITES else None
        if estimer(f, qualite) <= 1.5 * poids:
            octets = encoder(f, qualite)
            if octets and len(octets) <= poids:
                return f, qualite, octets
    for f in [f for f in images.QUALITES if f in formats]:   # sinon le plus efficace, à la plus haute qualité qui passe
        bas, _, haut = images.QUALITES[f]
        correction = 1   # écart entre la prévision et le vrai poids
        if estimer(f, bas) > 1.5 * poids:
            continue
        while haut > bas:
            qualite, trop = bas, haut
            while trop - qualite > 1:
                milieu = (qualite + trop) // 2
                if estimer(f, milieu) * correction <= poids:
                    qualite = milieu
                else:
                    trop = milieu
            octets = encoder(f, qualite)
            if not octets:
                break
            if len(octets) <= poids:
                return f, qualite, octets
            correction, haut = len(octets) / estimer(f, qualite), qualite
    return None
