import zipfile

import conversion
import formats
from conversion import allegement


def alleger_office(source, dossier, progression, poids, acceptes=None, cote=None, reduire=True):
    """(fichier, bilan) : les images d'un Word, PowerPoint, Excel ou OpenDocument sont recompressées juste assez ; le texte et la
    mise en page ne changent pas."""
    ext = formats.extension(source.name)
    bilan = allegement._bilan("office", ext, images=0)
    if source.stat().st_size <= poids:
        return source, bilan
    try:
        with zipfile.ZipFile(source) as z:
            signe = any(n.startswith("_xmlsignatures/") or n == "META-INF/documentsignatures.xml" for n in z.namelist())
            protege = any(e.flag_bits & 1 for e in z.infolist())
        if signe or protege:
            raise conversion.ErreurConversion("Ce document est signé : l'alléger annulerait sa signature." if signe else "Ce document est protégé par un mot de passe.")
        trouve = allegement._premier_niveau(lambda c, q: allegement._office_allege(source, c, q, progression), poids, reduire, progression)
    except (zipfile.BadZipFile, NotImplementedError, EOFError) as e:
        raise conversion.ErreurConversion("Document illisible ou endommagé.") from e
    if not trouve:
        raise allegement._impossible(poids, "le document", "Ce qui pèse n'est peut-être pas une image. Augmentez le poids maximum." if reduire
                                     else "Autorisez la réduction des dimensions des images.")
    sortie = dossier / f"{source.stem}-allege.{ext}"
    sortie.write_bytes(trouve[0])
    bilan.update(images=trouve[1], intacte=False)
    return sortie, bilan
