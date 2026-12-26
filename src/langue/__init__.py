"""Fily en anglais. Le code et les pages restent écrits en français ; tout est traduit à la sortie, d'après les catalogues de
web/langues/en (un texte français, sa traduction sur la ligne suivante, une ligne vide) : pages.txt pour le HTML, scripts.txt pour
le JavaScript servi, messages.txt pour ce que dit le serveur. Un texte sans traduction reste en français ; tests/test_langue.py échoue
s'il en manque un."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par langue.nom
from .courante import courante  # noqa: E402,F401
from ._de_windows import _de_windows  # noqa: E402,F401
from ._catalogue import _catalogue  # noqa: E402,F401
from ._morceaux_html import _morceaux_html  # noqa: E402,F401
from ._litteraux_js import _litteraux_js  # noqa: E402,F401
from ._anglais import _anglais  # noqa: E402,F401
from ._gabarits import _gabarits  # noqa: E402,F401
from .page import page  # noqa: E402,F401
from .script import script  # noqa: E402,F401
from .message import message  # noqa: E402,F401
from .reponse import reponse  # noqa: E402,F401
