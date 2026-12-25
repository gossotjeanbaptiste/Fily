from conversion import infos


def _pdf_sans(lu, sortie, garder):
    """Copie du PDF sans ses infos, sauf les sortes gardées. Réécrit en entier : rien des versions d'avant ne reste."""
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, StreamObject
    gardees = {cle: valeur for cle, valeur in (lu.metadata or {}).items() if infos.TEXTES.get(cle[1:].lower(), "titre") in garder}
    trouve = infos._lire_pdf(lu)
    for sorte, cle in (("auteur", "/Author"), ("logiciel", "/Creator"), ("titre", "/Title")):   # info du seul XMP
        if sorte in garder and sorte in trouve and not any(infos.TEXTES.get(c[1:].lower(), "titre") == sorte for c in gardees):
            gardees[cle] = trouve[sorte][0]
    neuf = PdfWriter(clone_from=lu)
    neuf.metadata = None
    for objet in neuf._objects:
        if not isinstance(objet, DictionaryObject):
            continue
        for cle in ("/Metadata", "/PieceInfo", "/LastModified"):   # une image ou une page peut avoir les siennes
            objet.pop(cle, None)
        if isinstance(objet, StreamObject) and objet.get("/Filter") in ("/DCTDecode", ["/DCTDecode"]):   # photo rangée telle quelle
            try:
                objet._data = infos._jpeg_sans(objet._data, None)[0]
            except Exception:   # photo bancale : laissée comme elle est, le PDF reste lisible
                pass
    for commentaire in infos._commentaires(neuf):
        for cle in ("/T", "/M", "/CreationDate"):
            if infos.TEXTES[cle[1:].lower()] not in garder:
                commentaire.pop(cle, None)
    if gardees:
        neuf.metadata = gardees
    neuf.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)   # l'ancien XMP, que rien ne désigne plus
    neuf.write(str(sortie))
