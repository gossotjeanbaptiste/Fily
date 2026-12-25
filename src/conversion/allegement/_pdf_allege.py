import io

from conversion import allegement


def _pdf_allege(source, cote, qualite, progression):
    """(octets du PDF, nombre d'images refaites). qualite None : seulement rangé et compressé, sans perte.
    Le texte, les liens et les formulaires ne sont pas touchés."""
    from pypdf import PdfWriter
    from pypdf.generic import NameObject, NumberObject, StreamObject
    pdf, refaites = PdfWriter(clone_from=str(source)), 0
    for objet in pdf._objects if qualite else ():
        if not isinstance(objet, StreamObject) or objet.get("/Subtype") != "/Image" or len(objet._data) < 10_000:
            continue
        progression(None)
        # masques, images en noir et blanc (scans) et couleurs recodées : une photo JPEG les abîmerait ou les alourdirait
        if objet.get("/ImageMask") or "/Mask" in objet or "/Decode" in objet or objet.get("/BitsPerComponent") == 1:
            continue
        masque = objet.pop(NameObject("/SMask"), None)   # décodée seule : sa transparence reste rangée à côté
        try:
            im = objet.decode_as_image()
            im.load()
            if im.mode not in ("RGB", "L", "P"):   # CMJN (imprimerie) : couleurs trop faciles à fausser
                continue
            im = im.convert("RGB") if im.mode == "P" else im
            im.info.clear()
            octets = allegement._recompresser(im, cote, qualite)
        except Exception:   # image abîmée ou d'un genre rare : elle reste comme elle est
            continue
        finally:
            if masque is not None:
                objet[NameObject("/SMask")] = masque
        if len(octets) >= len(objet._data):
            continue
        espace = objet.get("/ColorSpace")
        espace = espace.get_object() if espace is not None else None
        if not (isinstance(espace, list) and espace[0] == "/ICCBased"):   # un profil de couleurs vaut toujours
            objet[NameObject("/ColorSpace")] = NameObject("/DeviceGray" if im.mode == "L" else "/DeviceRGB")
        l, h = im.size if not cote or max(im.size) <= cote else (max(1, c * cote // max(im.size)) for c in im.size)
        objet._data = octets
        objet.pop(NameObject("/DecodeParms"), None)
        objet.update({NameObject("/Filter"): NameObject("/DCTDecode"), NameObject("/BitsPerComponent"): NumberObject(8),
                      NameObject("/Width"): NumberObject(l), NameObject("/Height"): NumberObject(h)})
        refaites += 1
    for page in pdf.pages:
        page.compress_content_streams()
    pdf.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    tampon = io.BytesIO()
    pdf.write(tampon)
    return tampon.getvalue(), refaites
