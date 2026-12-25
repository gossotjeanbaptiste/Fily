"""Infos cachées d'une photo ou d'un PDF : les montrer, et en faire une copie sans elles. Une photo n'est jamais
recompressée : seules les parties du fichier qui portent ces infos sont enlevées, l'image reste la même au pixel près."""

EXTENSIONS = {"jpg", "jpeg", "png", "webp", "heic", "heif", "avif", "pdf"}
NOMS = {"lieu": "Lieu", "auteur": "Auteur", "appareil": "Appareil", "date": "Dates", "logiciel": "Logiciel",
        "titre": "Titre et commentaires"}
DETAILS, GPS, ORIENTATION, FABRICANT = 0x8769, 0x8825, 0x0112, 0x927C   # Exif : sous-ensembles et champs à part
# champs Exif de chaque sorte, dans l'image puis dans ses détails
CHAMPS = {"auteur": {0x013B, 0x8298, 0x9C9D, 0xA430}, "appareil": {0x010F, 0x0110, 0x013C, 0xA431, 0xA433, 0xA434, 0xA435, 0xA420},
          "date": {0x0132, 0x9003, 0x9004, 0x9010, 0x9011, 0x9012, 0x9290, 0x9291, 0x9292}, "logiciel": {0x0131, 0x000B},
          "titre": {0x010E, 0x9C9B, 0x9C9C, 0x9C9E, 0x9C9F, 0x9286}}
SANS_INTERET = {0x9290, 0x9291, 0x9292, 0x9010, 0x9011, 0x9012, 0xA420}   # retirés, mais pas montrés (fuseaux, numéros internes)
# une info gardée qui n'était pas dans l'Exif (XMP, IPTC, texte d'un PNG) y est recopiée, dans ce champ
RECOPIE = {"auteur": 0x013B, "appareil": 0x0110, "logiciel": 0x0131, "titre": 0x010E}
# mêmes sortes dans les autres façons d'écrire ces infos : XMP (en minuscules), IPTC, textes d'un PNG et d'un PDF
XMP = {"lieu": {"gpslatitude", "gpslongitude", "city", "country", "countryname", "state", "location", "sublocation", "provincestate"},
       "auteur": {"creator", "artist", "rights", "authorsposition", "ownername", "cameraownername", "credit", "personinimage"},
       "appareil": {"make", "model", "lens", "lensmodel", "serialnumber", "bodyserialnumber", "lensserialnumber"},
       "date": {"createdate", "modifydate", "datecreated", "datetimeoriginal", "datetimedigitized"},
       "logiciel": {"creatortool", "software", "producer"}, "titre": {"title", "description", "subject", "headline", "keywords", "usercomment"}}
IPTC = {"lieu": {90, 92, 95, 101}, "auteur": {80, 85, 110, 115, 116}, "date": {55, 60, 62}, "logiciel": {65}, "titre": {5, 25, 105, 120}}
TEXTES = {"author": "auteur", "artist": "auteur", "copyright": "auteur", "creator": "logiciel", "producer": "logiciel", "software": "logiciel",
          "creation time": "date", "date:create": "date", "date:modify": "date", "date:timestamp": "date", "creationdate": "date", "moddate": "date", "t": "auteur", "m": "date",
          "source": "appareil"}   # le reste : titre et commentaires

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par infos.nom
from ._propre import _propre  # noqa: E402,F401
from ._lire_exif import _lire_exif  # noqa: E402,F401
from ._lire_xmp import _lire_xmp  # noqa: E402,F401
from ._lire_image import _lire_image  # noqa: E402,F401
from ._commentaires import _commentaires  # noqa: E402,F401
from ._lire_pdf import _lire_pdf  # noqa: E402,F401
from ._nouvel_exif import _nouvel_exif  # noqa: E402,F401
from ._jpeg_sans import _jpeg_sans  # noqa: E402,F401
from ._png_sans import _png_sans  # noqa: E402,F401
from ._webp_sans import _webp_sans  # noqa: E402,F401
from ._boites import _boites  # noqa: E402,F401
from ._heif_sans import _heif_sans  # noqa: E402,F401
from ._pdf_sans import _pdf_sans  # noqa: E402,F401
from .lire_infos import lire_infos  # noqa: E402,F401
from .retirer_infos import retirer_infos  # noqa: E402,F401
