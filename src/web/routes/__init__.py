"""Routes du serveur web : une par fichier."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par routes.nom
from .accueil import accueil  # noqa: E402,F401
from .fichier_statique import fichier_statique  # noqa: E402,F401
from .info import info  # noqa: E402,F401
from .detecter import detecter  # noqa: E402,F401
from ._executer import _executer  # noqa: E402,F401
from ._preparer_unreal import _preparer_unreal  # noqa: E402,F401
from .licences import licences  # noqa: E402,F401
from ._lire_exigences import _lire_exigences  # noqa: E402,F401
from .convertir import convertir  # noqa: E402,F401
from ._telecharger_lien import _telecharger_lien  # noqa: E402,F401
from .lien_infos import lien_infos  # noqa: E402,F401
from .lien_telecharger import lien_telecharger  # noqa: E402,F401
from .tache import tache  # noqa: E402,F401
from .recevoir import recevoir  # noqa: E402,F401
from .taches import taches  # noqa: E402,F401
from .supprimer_tache import supprimer_tache  # noqa: E402,F401
from .telecharger import telecharger  # noqa: E402,F401
from .apercu import apercu  # noqa: E402,F401
from .archive import archive  # noqa: E402,F401
from .quitter import quitter  # noqa: E402,F401
from .parametres_route import parametres_route  # noqa: E402,F401
from .encodeurs import encodeurs  # noqa: E402,F401
from .erreur_interne import erreur_interne  # noqa: E402,F401
from .trop_gros import trop_gros  # noqa: E402,F401
from .file_attente import file_attente  # noqa: E402,F401
from .pdf_ajouter import pdf_ajouter  # noqa: E402,F401
from .pdf_vignette import pdf_vignette  # noqa: E402,F401
from .pdf_creer import pdf_creer  # noqa: E402,F401
from .couper_ajouter import couper_ajouter  # noqa: E402,F401
from .couper_image import couper_image  # noqa: E402,F401
from .couper_lancer import couper_lancer  # noqa: E402,F401
from .infos_ajouter import infos_ajouter  # noqa: E402,F401
from .infos_retirer import infos_retirer  # noqa: E402,F401
