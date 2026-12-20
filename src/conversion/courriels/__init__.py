"""Conversions d'e-mails (.eml enregistré par un logiciel de messagerie, .msg d'Outlook) en page HTML, PDF ou texte :
en-têtes (sujet, expéditeur, destinataires, date), corps, et la liste des pièces jointes (non converties)."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par courriels.nom
from ._lire_eml import _lire_eml  # noqa: E402,F401
from ._lire_msg import _lire_msg  # noqa: E402,F401
from ._en_fragment import _en_fragment  # noqa: E402,F401
from .convertir_courriel import convertir_courriel  # noqa: E402,F401
