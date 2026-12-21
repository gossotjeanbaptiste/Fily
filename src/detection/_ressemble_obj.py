MOTS = {"v", "vn", "vt", "vp", "f", "l", "p", "o", "g", "s", "usemtl", "mtllib"}


def _ressemble_obj(texte):
    """Modèle 3D OBJ : chaque ligne commence par un mot du format (v x y z pour un sommet, f pour une face…), avec au
    moins trois sommets. La dernière ligne, peut-être coupée, est ignorée."""
    lignes = [l.split(None, 1)[0] for l in texte.replace("\r", "").split("\n")[:-1] if l.strip() and not l.lstrip().startswith("#")]
    return sum(m == "v" for m in lignes) >= 3 and all(m in MOTS for m in lignes)
