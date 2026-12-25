import xml.etree.ElementTree as ET

import conversion


def lire_xml(source):
    """Contenu d'un XML : {"racine": {"@attribut": …, "balise": …, "#text": …}} ; une balise répétée devient une liste.
    Les préfixes d'espace de noms sont retirés, et l'ordre entre balises de noms différents n'est pas gardé."""
    def nom(n):
        return n.rsplit("}", 1)[-1]

    def valeur(e):
        objet = {f"@{nom(k)}": v for k, v in e.attrib.items()}
        for enfant in e:
            cle, v = nom(enfant.tag), valeur(enfant)
            if cle not in objet:
                objet[cle] = v
            elif isinstance(objet[cle], list):
                objet[cle].append(v)
            else:
                objet[cle] = [objet[cle], v]
        texte = " ".join(t.strip() for t in (e.text, *(c.tail for c in e)) if t and t.strip())
        if not objet:
            return texte or None
        return {**objet, "#text": texte} if texte else objet
    try:
        racine = ET.fromstring(source.read_bytes())   # octets : le XML dit lui-même son encodage
        return {nom(racine.tag): valeur(racine)}
    except (ET.ParseError, ValueError, LookupError, RecursionError) as e:
        raise conversion.ErreurConversion("XML invalide.") from e
