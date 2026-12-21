"""Modèles 3D (STL, 3MF, OBJ, PLY, GLB, OFF) convertis entre eux avec trimesh : la géométrie est gardée ; couleurs et
textures seulement là où les deux formats les connaissent."""

# une fonction par fichier ; ré-exportées ici : appeler et remplacer (tests) par modeles3d.nom
from .convertir_modele3d import convertir_modele3d  # noqa: E402,F401
