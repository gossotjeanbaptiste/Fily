from PIL import Image, IptcImagePlugin

import formats  # noqa: F401  (active la lecture des HEIC)
from conversion import infos


def _lire_image(source):
    """(Exif de Pillow, infos de l'Exif, infos écrites ailleurs : XMP, IPTC, textes d'un PNG, commentaire d'un JPEG)."""
    ailleurs = {}

    def ajouter(sorte, valeur):
        if texte := infos._propre(valeur):
            ailleurs.setdefault(sorte, []).append(texte)

    with Image.open(source) as im:
        if im.format == "PNG":
            im.load()   # un PNG peut les ranger après l'image
        exif = im.getexif()
        dedans = infos._lire_exif(exif)
        if xmp := im.info.get("xmp"):
            for sorte, valeurs in infos._lire_xmp(xmp if isinstance(xmp, bytes) else xmp.encode()).items():
                ailleurs.setdefault(sorte, []).extend(valeurs)
        for (groupe, champ), valeur in ((IptcImagePlugin.getiptcinfo(im) or {}) if im.format in ("JPEG", "MPO") else {}).items():
            for sorte, champs in infos.IPTC.items():
                if groupe == 2 and champ in champs:
                    ajouter(sorte, valeur)
        for cle, valeur in getattr(im, "text", {}).items():
            if cle != "XML:com.adobe.xmp" and not cle.startswith("Raw profile"):
                ajouter(infos.TEXTES.get(cle.lower(), "titre"), valeur)
        if im.format in ("JPEG", "MPO") and im.info.get("comment"):
            ajouter("titre", im.info["comment"])
    return exif, dedans, ailleurs
