import threading

import numpy
from PIL import Image, ImageChops

import conversion
import parametres
from conversion import images

COTE = 1024                 # taille d'image attendue par le modèle
VERROU = threading.Lock()   # une image à la fois : un seul téléchargement du modèle, et 1,2 Go de mémoire et non 2,4


def _enlever_fond(im, progression, dossier):
    """L'image en RGBA, fond transparent : IS-Net note chaque pixel de 0 (fond) à 1 (sujet).
    progression reçoit un nombre pendant la récupération du modèle, puis None pendant le détourage : la page s'en sert
    pour dire ce qui se passe. dossier reçoit deux petites images pour l'aperçu, avant.apercu et apres.apercu (WEBP)
    que tout navigateur affiche, même quand la photo est un HEIC ou un RAW."""
    im = images._adapter(im, "png").convert("RGBA")
    # shortcut: masque calculé en 1024 x 1024 puis agrandi, contours un peu doux sur une très grande photo ; un modèle plus fin si ça gêne
    vue = numpy.asarray(images._aplatir(im).resize((COTE, COTE), Image.Resampling.LANCZOS), numpy.float32)
    vue = vue / max(vue.max(), 1) - 0.5
    with VERROU:
        modele = images._modele_fond(progression)
        progression(None)
        import cv2
        cv2.setNumThreads(parametres.coeurs() or -1)   # jauge Ménager le PC ; -1 : tous les cœurs (0 n'en prendrait qu'un)
        # lu par numpy : OpenCV n'ouvre pas un chemin accentué (C:\Users\Jérôme)
        reseau = cv2.dnn.readNetFromONNX(numpy.fromfile(modele, numpy.uint8))
        reseau.setInput(vue.transpose(2, 0, 1)[None])
        masque = numpy.squeeze(reseau.forward()).clip(0, 1)
    if masque.max() < 0.5:
        raise conversion.ErreurConversion("Aucun sujet trouvé sur cette image : le fond n'a pas été enlevé.")
    masque = Image.fromarray((masque * 255).astype("uint8")).resize(im.size, Image.Resampling.BICUBIC)
    avant = im.copy()
    im.putalpha(ImageChops.multiply(im.getchannel("A"), masque))   # ce qui était déjà transparent le reste
    for nom, vue in ("avant", avant), ("apres", im.copy()):
        vue.thumbnail((1600, 1600))
        vue.save(dossier / f"{nom}.apercu", "WEBP", quality=85)
    return im
