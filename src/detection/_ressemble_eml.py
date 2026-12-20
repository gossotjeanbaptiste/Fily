import re

ENTETE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*):[ \t]")
CONNUS = {"from", "to", "subject", "date", "received", "return-path", "message-id", "mime-version", "delivered-to", "cc"}


def _ressemble_eml(texte):
    """Un e-mail enregistré (.eml) : il commence par des en-têtes « Nom: valeur », dont au moins deux d'un courriel
    (From, To, Subject, Date, Received…), avant la première ligne vide."""
    noms = set()
    for ligne in texte.lstrip("﻿").splitlines()[:60]:
        if not ligne.strip():
            break
        if ligne[:1] in " \t":   # suite de l'en-tête précédent
            continue
        m = ENTETE.match(ligne)
        if not m:
            return False
        noms.add(m[1].lower())
    return len(noms & CONNUS) >= 2
