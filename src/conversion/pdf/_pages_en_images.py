import io
import zipfile

from conversion import pdf

FORMATS = {"png": ("PNG", {}), "jpg": ("JPEG", {"quality": 92}), "webp": ("WEBP", {"quality": 90})}


def _pages_en_images(doc, sortie, cible, progression):
    """Chaque page en image : une seule page donne l'image, plusieurs donnent un .zip (page-001.png…).
    Renvoie le chemin produit."""
    nom, options = FORMATS[cible]
    n = len(doc)
    if n == 1:
        doc[0].render(scale=pdf.DPI / 72).to_pil().save(sortie, nom, **options)
        return sortie
    archive = sortie.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as z:   # images déjà compressées
        for i in range(n):
            progression(i / n)   # lève une erreur si le fichier est retiré de la liste : on s'arrête là
            image = io.BytesIO()
            doc[i].render(scale=pdf.DPI / 72).to_pil().save(image, nom, **options)
            z.writestr(f"page-{i + 1:0{max(3, len(str(n)))}}.{cible}", image.getvalue())
    return archive
