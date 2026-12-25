import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import unquote

import conversion
from conversion import documents


def _lire_epub(source):
    """Livre EPUB -> (morceau de HTML, titre) : ses chapitres, dans l'ordre de lecture. Les images deviennent leur texte
    alternatif, et les liens d'un chapitre à l'autre du simple texte."""
    def chemin(dossier, href):
        return posixpath.normpath(posixpath.join(dossier, unquote(href.split("#")[0])))
    try:
        with zipfile.ZipFile(source) as z:
            opf = ET.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
            livre, dossier = ET.fromstring(z.read(opf)), posixpath.dirname(opf)
            fichiers = {i.get("id"): chemin(dossier, i.get("href")) for i in livre.iterfind(".//{*}manifest/{*}item")}
            chapitres = [fichiers[i.get("idref")] for i in livre.iterfind(".//{*}spine/{*}itemref") if i.get("idref") in fichiers]
            if "META-INF/encryption.xml" in z.namelist():   # courant pour des polices ; pour un chapitre, c'est un verrou (DRM)
                proteges = {unquote(r.get("URI", "")) for r in ET.fromstring(z.read("META-INF/encryption.xml")).iterfind(".//{*}CipherReference")}
                if proteges & set(chapitres):
                    raise conversion.ErreurConversion("Ce livre est protégé (DRM) : Fily ne peut pas le lire.")
            morceaux = [documents._nettoyer_html(conversion._decoder(z.read(c)))[0] for c in chapitres]
            titre = (livre.findtext(".//{*}metadata/{*}title") or "").strip()
    except (zipfile.BadZipFile, ET.ParseError, KeyError, AttributeError, NotImplementedError, EOFError) as e:
        raise conversion.ErreurConversion("Ce livre EPUB est abîmé : Fily ne peut pas le lire.") from e
    fragment = documents._images_en_texte("\n<hr>\n".join(morceaux))
    # XHTML : une balise vide « <a id="p1"/> » resterait ouverte dans une page HTML
    fragment = re.sub(r"<(a|span|div|p|i|b|em|strong|td|th|li)\b([^>]*)/>", r"<\1\2></\1>", fragment)
    fragment = re.sub(r"""(<a\b[^>]*?)\shref=(["'])(?!https?:|mailto:).*?\2""", r"\1", fragment, flags=re.S)
    return fragment, titre or source.stem
