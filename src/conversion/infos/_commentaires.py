from pypdf.generic import DictionaryObject


def _commentaires(doc):
    """Annotations d'un PDF ouvert par pypdf : leur auteur est dans /T, leurs dates dans /M et /CreationDate. Sans les champs de
    formulaire, dont /T est le nom."""
    for page in doc.pages:
        annotations = page.get("/Annots")
        annotations = annotations.get_object() if annotations is not None else None
        for a in annotations if isinstance(annotations, list) else ():
            a = a.get_object()
            if isinstance(a, DictionaryObject) and a.get("/Subtype") != "/Widget":
                yield a
