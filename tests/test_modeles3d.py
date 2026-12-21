"""Modèles 3D : reconnus à leur contenu (le STL binaire à sa taille), convertis entre eux avec trimesh."""
import io

import pytest
import trimesh

import conversion
import formats
from conversion import convertir
from detection import detecter, detecter_fichier

ENTREES = sorted(formats.ENTREES["modele3d"])


def _scene():
    return trimesh.Scene([trimesh.creation.box(), trimesh.creation.icosphere(subdivisions=1).apply_translation([3, 0, 0])])


@pytest.fixture(params=ENTREES)
def modele(request, tmp_path):
    ext = request.param
    contenu = (_scene().to_mesh() if ext in ("stl", "ply", "off") else _scene()).export(file_type=ext)
    chemin = tmp_path / f"piece.{ext}"
    chemin.write_bytes(contenu.encode() if isinstance(contenu, str) else contenu)
    return chemin


def test_reconnu_meme_sans_extension(modele, tmp_path):
    anonyme = tmp_path / "sans_nom"
    anonyme.write_bytes(modele.read_bytes())
    assert detecter_fichier(anonyme, "sans_nom") == modele.suffix[1:]


@pytest.mark.parametrize("cible", formats.SORTIES["modele3d"])
def test_conversion(modele, cible, tmp_path):
    sortie = convertir(modele, cible, _dossier(tmp_path))
    relu = trimesh.load(io.BytesIO(sortie.read_bytes()), file_type=cible, force="scene")
    assert relu.to_mesh().faces.shape[0] >= 12   # au moins le cube


def test_stl_texte_et_faux_obj():
    stl = trimesh.creation.box().export(file_type="stl_ascii").encode()
    assert detecter(stl, stl, "piece") == "stl"
    notes = b"v pour victoire\nf pour fin\nautre ligne\n"
    assert detecter(notes, notes, "notes") == "txt"


def test_stl_binaire_seulement_a_sa_taille():
    stl = trimesh.creation.box().export(file_type="stl")
    assert detecter(stl, stl, "piece", len(stl)) == "stl"
    assert detecter(stl, stl, "piece", len(stl) + 1) != "stl"


def _obj_piege(dossier):
    """OBJ dont le matériau pointe vers une image du disque, hors du fichier déposé."""
    from PIL import Image
    Image.new("RGB", (7, 5), "red").save(dossier / "photo_privee.png")   # taille reconnaissable
    (dossier / "piege.mtl").write_text("newmtl m\nmap_Kd photo_privee.png\n", encoding="utf-8")
    obj = dossier / "piege.obj"
    obj.write_text("mtllib piege.mtl\nusemtl m\nv 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nf 1/1 2/2 3/3\n", encoding="utf-8")
    return obj


def test_un_obj_ne_fait_pas_lire_d_autres_fichiers(tmp_path):
    obj = _obj_piege(tmp_path)
    assert _taille_texture(trimesh.load(obj, force="scene")) == (7, 5)   # chargé par son chemin, trimesh suit le lien
    sortie = convertir(obj, "glb", _dossier(tmp_path))
    assert _taille_texture(trimesh.load(sortie, force="scene")) != (7, 5)


def _taille_texture(scene):
    materiau = list(scene.geometry.values())[0].visual.material
    image = getattr(materiau, "image", None) or getattr(materiau, "baseColorTexture", None)
    return image.size if image is not None else None


def test_fichier_casse(tmp_path):
    casse = tmp_path / "casse.ply"
    casse.write_bytes(b"ply\nformat binary_little_endian 1.0\nelement vertex 99\n")
    with pytest.raises(conversion.ErreurConversion):
        convertir(casse, "stl", tmp_path)


def _dossier(tmp_path):
    """Dossier de sortie à part : un modèle converti vers son propre format ne doit pas s'écraser."""
    dossier = tmp_path / "sortie"
    dossier.mkdir(exist_ok=True)
    return dossier
