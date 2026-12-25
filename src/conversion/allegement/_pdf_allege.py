import io

from conversion import allegement


def _pdf_allege(source, cote, qualite, progression):
    """(octets du PDF, nombre d'images refaites). qualite None : seulement rangé et compressé, sans perte.
    Le texte, les liens et les formulaires ne sont pas touchés."""
    from pypdf import PdfWriter
    from pypdf.generic import NameObject, NumberObject, StreamObject
    pdf, refaites = PdfWriter(clone_from=str(source)), 0

    def refaire(objet):
        """(octets du JPEG, dimensions et mode avant) ou None si l'image reste comme elle est."""
        # masques, images en noir et blanc (scans) et couleurs recodées : une photo JPEG les abîmerait ou les alourdirait
        if objet.get("/ImageMask") or "/Mask" in objet or "/Matte" in objet or objet.get("/BitsPerComponent") == 1:
            return None
        masque = objet.pop(NameObject("/SMask"), None)   # décodée seule : sa transparence reste rangée à côté
        try:
            decode = objet["/Decode"] if "/Decode" in objet else []
            if [float(v) for v in decode] != [0, 1] * (len(decode) // 2):   # [0 1] : la valeur normale, qui ne change rien
                return None
            im = objet.decode_as_image()
            im.load()
            if im.mode not in ("RGB", "L", "P") or im.mode == "P" and decode:   # CMJN (imprimerie) : couleurs trop faciles à fausser
                return None
            im = im.convert("RGB") if im.mode == "P" else im
            im.info.clear()
            octets = allegement._recompresser(im, cote, qualite)
        except Exception:   # image abîmée ou d'un genre rare : elle reste comme elle est
            return None
        finally:
            if masque is not None:
                objet[NameObject("/SMask")] = masque
        return (octets, im.size, im.mode) if len(octets) < len(objet._data) else None

    candidates = [o for o in pdf._objects if isinstance(o, StreamObject) and o.get("/Subtype") == "/Image" and len(o._data) >= 10_000] if qualite else []
    for objet, nouveau in zip(candidates, allegement._en_parallele(refaire, candidates, progression)):
        if not nouveau:
            continue
        octets, taille, mode = nouveau
        espace = objet.get("/ColorSpace")
        espace = espace.get_object() if espace is not None else None
        if not (isinstance(espace, list) and espace[0] == "/ICCBased"):   # un profil de couleurs vaut toujours
            objet[NameObject("/ColorSpace")] = NameObject("/DeviceGray" if mode == "L" else "/DeviceRGB")
        l, h = taille if not cote or max(taille) <= cote else (max(1, c * cote // max(taille)) for c in taille)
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
