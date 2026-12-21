import io

import conversion
import formats

# formats qui ne gardent qu'un seul maillage : les objets d'une scène y sont fusionnés
UN_SEUL_MAILLAGE = {"stl", "ply", "off"}


def convertir_modele3d(source, sortie, cible):
    """Modèle 3D -> STL, 3MF, OBJ, GLB ou PLY. Le fichier est lu en mémoire, sans chemin : un OBJ ou un GLB ne peut
    pas faire lire d'autres fichiers du disque (matériaux, textures)."""
    import trimesh
    # shortcut: tout le fichier en mémoire, sans souci pour des modèles de quelques centaines de Mo ; lire en flux sinon
    donnees = io.BytesIO(source.read_bytes())
    try:
        # résolveur vide : sans lui, trimesh va chercher matériaux et textures sur le disque
        scene = trimesh.load(donnees, file_type=formats.extension(source.name), force="scene",
                             resolver=trimesh.resolvers.ZipResolver({}))
    except Exception as e:
        raise conversion.ErreurConversion("Fichier 3D illisible ou endommagé.") from e
    if not scene.geometry:
        raise conversion.ErreurConversion("Ce fichier 3D ne contient aucun objet.")
    modele = scene.to_mesh() if cible in UN_SEUL_MAILLAGE else scene
    produit = modele.export(file_type=cible)
    sortie.write_bytes(produit.encode("utf-8") if isinstance(produit, str) else produit)
