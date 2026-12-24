"""Assets Unreal Engine (.uasset, .umap) vers fichiers utilisables, avec fily-unreal.exe (CUE4Parse, comme FModel) :
texture en PNG, modèle 3D en glTF (.glb), son en WAV, le reste en JSON."""
import re

COMPAGNONS = (".uexp", ".ubulk", ".uptnl")    # morceaux d'un asset cuit, sans signature : rattachés par leur nom
JEU_PAR_DEFAUT = "GAME_UE5_4"
JEU_VALIDE = re.compile(r"GAME_[A-Za-z0-9_]{1,60}")   # nom d'une version de CUE4Parse (EGame)
SIGNATURE_USMAP = b"\xc4\x30"
LIMITE = 600   # secondes laissées à fily-unreal pour un asset

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par unreal.nom
from .fily_unreal_exe import fily_unreal_exe  # noqa: E402,F401
from .lancer_outil import lancer_outil  # noqa: E402,F401
from .convertir_unreal import convertir_unreal  # noqa: E402,F401
