import conversion
from conversion import images


def _modele_fond(progression):
    """Le modèle IS-Net, récupéré à la première image détourée : l'installeur pèse 178 Mo de moins."""
    return conversion._recuperer_modele(images.MODELE_FOND, images.MODELE_FOND_URL, images.MODELE_FOND_SHA256,
                                        "Le modèle qui enlève le fond (178 Mo, une seule fois) n'a pas pu être récupéré.", progression)
