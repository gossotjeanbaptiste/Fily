import re

# un demi-octet par caractère, celui de poids faible d'abord ; 15 : le caractère suit, tel quel
_ALPHABET = "0123456789. \nGX"
_COMMANDE = re.compile(rb"\xff\xff(.)", re.S)
_TASSE = re.compile(rb"([^\x0f\x1f\x2f\x3f\x4f\x5f\x6f\x7f\x8f\x9f\xaf\xbf\xcf\xdf\xef\xf0-\xfb\xfd-\xff]+)|([\xf0-\xfe])(.?)|\xff(.{0,2})|(.)(.?)", re.S)
_LIGNE_G = re.compile(r"^G[^ \n]+", re.M)
_ESPACES = {ord(c): " " + c for c in "XYZEFIJRSGPWHCA"}   # paramètres dont l'espace a été retiré


def _tables(alphabet):
    """Texte d'un octet : ses caractères connus. Après une fin de ligne, le poids fort n'est que du remplissage."""
    return {o: alphabet[o & 15:(o & 15) + 1] + ("" if o & 15 == 12 else alphabet[o >> 4:(o >> 4) + 1]) for o in range(256)}


_SANS_ESPACE, _AVEC_ESPACE = _tables(_ALPHABET.replace(" ", "E")), _tables(_ALPHABET)


def _meatpack(donnees):
    """G-code texte d'un bloc MeatPack : deux caractères courants par octet, sans espaces dans les lignes G."""
    sortie, tasse, sans_espace = [], False, False
    morceaux = _COMMANDE.split(donnees)   # texte, commande, texte, commande…
    for i, morceau in enumerate(morceaux):
        if i % 2:
            commande = morceau[0]
            tasse = True if commande == 251 else False if commande in (249, 250) else tasse
            sans_espace = True if commande == 247 else False if commande == 246 else sans_espace
        elif not tasse:
            sortie.append(morceau.decode("latin-1"))
        else:
            connus = _SANS_ESPACE if sans_espace else _AVEC_ESPACE

            def lire(m):
                serie, bas, suivant, deux, haut, premier = m.groups()
                if serie:
                    return serie.decode("latin-1").translate(connus)
                if bas:   # connu, puis tel quel
                    return connus[bas[0]] + suivant.decode("latin-1")
                if haut:   # tel quel, puis connu
                    return premier.decode("latin-1") + connus[haut[0]]
                return (deux or b"").decode("latin-1")
            sortie.append("".join(map(lire, _TASSE.finditer(morceau))))
    texte = "".join(sortie)
    return _LIGNE_G.sub(lambda m: "G" + m[0][1:].translate(_ESPACES), texte).encode("latin-1")
