import xml.etree.ElementTree as ET

from conversion import infos


def _lire_xmp(xmp):
    """Infos d'un bloc XMP (XML d'Adobe, dans les photos retouchées et les PDF) : {sorte: [valeurs]}."""
    trouve = {}
    debut, fin = xmp.find(b"<x:xmpmeta"), xmp.rfind(b">")
    debut = debut if debut >= 0 else max(0, xmp.find(b"<rdf:RDF"))
    if b"<!DOCTYPE" in xmp:   # entités XML : jamais dans un vrai XMP
        return trouve
    try:
        racine = ET.fromstring(xmp[debut:fin + 1].split(b"<?xpacket end")[0].strip())
    except ET.ParseError:
        return trouve
    for e in racine.iter():
        if e.tag.endswith("rdf-syntax-ns#}Description"):   # le contenant, pas une description
            e.text, e.tag = None, ""
        for nom, valeurs in [(e.tag, e.itertext()), *((n, [v]) for n, v in e.attrib.items())]:
            sorte = next((s for s, noms in infos.XMP.items() if nom.rsplit("}", 1)[-1].lower() in noms), None)
            texte = " ".join(" ".join(valeurs).split())
            if sorte and texte:
                trouve.setdefault(sorte, []).append(texte)
    return trouve
