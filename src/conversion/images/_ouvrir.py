import io

from PIL import Image

import formats
from conversion import images

RAW = {"dng", "cr2", "cr3", "nef", "arw"}


def _ouvrir(source):
    """L'image d'un fichier, prête pour Pillow. Le format (vérifié à son contenu) dit comment la lire :
    SVG rendu par resvg, JPEG XL décodé par imagecodecs, photo RAW développée par LibRaw (rawpy), le reste par Pillow
    (PSD compris : l'image aplatie que Photoshop enregistre avec les calques)."""
    ext = formats.extension(source.name)
    if ext == "svg":
        import resvg_py
        # shortcut: un SVG aux dimensions démesurées est rendu en entier avant tout contrôle ; à brider si ça arrive
        png = resvg_py.svg_to_bytes(svg_path=str(source), resources_dir=str(source.parent))   # liens relatifs : le dossier du fichier
        return Image.open(io.BytesIO(bytes(png)))
    if ext == "jxl":
        import imagecodecs
        return images._depuis_tableau(imagecodecs.jpegxl_decode(source.read_bytes()))
    if ext in RAW:
        import rawpy
        with rawpy.imread(str(source)) as photo:
            im = Image.fromarray(photo.postprocess(use_camera_wb=True, output_bps=8))   # balance des blancs de l'appareil
            prise = photo.other.timestamp
        if prise and prise.year > 1970:   # 1970 : date absente
            date = prise.strftime("%Y:%m:%d %H:%M:%S")
            exif = im.getexif()   # repris par _profil_et_date
            exif[0x0132] = exif.get_ifd(images.DETAILS)[0x9003] = date
        return im
    if ext == "psd":   # Pillow voit les calques comme des images d'une animation : on ne garde que l'image aplatie
        with Image.open(source) as calques:
            return calques.copy()
    return Image.open(source)
