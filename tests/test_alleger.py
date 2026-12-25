"""Page Alléger : la meilleure image qui respecte ce qu'un site demande (poids, formats, pixels)."""
import io
import json
import time

import numpy
import pytest
from PIL import Image

import conversion
import web
from conversion import images

TOUS = ["avif", "jpg", "pdf", "png", "webp"]


def _photo(chemin, cote=700, alpha=False, **options):
    """Image détaillée, donc lourde : un dégradé et du grain."""
    grain = numpy.random.default_rng(1).integers(0, 60, (cote, cote, 3))
    pente = numpy.linspace(0, 190, cote)[None, :, None]
    im = Image.fromarray((grain + pente).astype("uint8"))
    if alpha:
        im.putalpha(Image.linear_gradient("L").resize(im.size))
    im.save(chemin, **options)
    return chemin


def _alleger(source, tmp_path, poids, acceptes=TOUS, **reste):
    dossier = tmp_path / "sortie"
    dossier.mkdir(exist_ok=True)
    return images.alleger_image(source, dossier, lambda p: None, poids, acceptes, **reste)


@pytest.mark.parametrize("cible", TOUS)
@pytest.mark.parametrize("poids", [60_000, 8_000])
def test_tient_dans_le_poids_quel_que_soit_le_format(tmp_path, cible, poids):
    sortie, bilan = _alleger(_photo(tmp_path / "p.jpg", quality=95), tmp_path, poids, [cible])
    assert 0 < sortie.stat().st_size <= poids and sortie.suffix == f".{cible}" and bilan["format"] == cible
    if cible == "pdf":
        assert sortie.read_bytes().startswith(b"%PDF")
    else:
        with Image.open(sortie) as im:
            assert list(im.size) == bilan["apres"]
    assert (tmp_path / "sortie" / "avant.apercu").exists() and (tmp_path / "sortie" / "apres.apercu").exists()


def test_deja_conforme_rendue_telle_quelle(tmp_path):
    source = _photo(tmp_path / "p.jpg")
    sortie, bilan = _alleger(source, tmp_path, 10_000_000, ["jpg"], cote=700)
    assert sortie == source and bilan["intacte"]
    assert not _alleger(source, tmp_path, 10_000_000, ["jpg"], cote=699)[1]["intacte"]
    assert not _alleger(source, tmp_path, 10_000_000, ["png"])[1]["intacte"]


def test_qualite_la_plus_haute_qui_passe(tmp_path):
    source = _photo(tmp_path / "p.png")
    encoder = lambda q: len(images._encoder(Image.open(source).convert("RGB"), "jpg", q, None, None))
    sortie, bilan = _alleger(source, tmp_path, encoder(75), ["jpg"])
    assert 73 <= bilan["qualite"] <= 75 and bilan["apres"] == [700, 700]


def test_grande_photo_compressee_en_entier_peu_de_fois(tmp_path, monkeypatch):
    """Son poids est prévu sur un échantillon : compresser 24 mégapixels à chaque essai prendrait une minute."""
    Image.linear_gradient("L").resize((2600, 2000)).convert("RGB").save(tmp_path / "p.png")
    _photo(tmp_path / "grain.png", 1500)
    with Image.open(tmp_path / "p.png") as fond, Image.open(tmp_path / "grain.png") as grain:
        fond.paste(grain, (900, 300))   # détails d'un seul côté : la prévision se trompe et doit être corrigée
        fond.save(tmp_path / "p.png")
    entieres, vrai = [], images._encoder

    def compter(im, *reste):
        if im.size == (2600, 2000):
            entieres.append(reste[:2])
        return vrai(im, *reste)
    monkeypatch.setattr(images, "_encoder", compter)
    sortie, bilan = _alleger(tmp_path / "p.png", tmp_path, 700_000, ["jpg", "webp"])
    assert 400_000 < sortie.stat().st_size <= 700_000 and bilan["apres"] == [2600, 2000] and len(entieres) <= 5, (bilan, entieres)


def test_dimensions_seulement_si_permis(tmp_path):
    source = _photo(tmp_path / "p.png")
    assert max(_alleger(source, tmp_path, 8_000, ["jpg"])[1]["apres"]) < 700
    with pytest.raises(conversion.ErreurConversion, match="8 Ko.*Autorisez la réduction"):
        _alleger(source, tmp_path, 8_000, ["jpg"], reduire=False)
    with pytest.raises(conversion.ErreurConversion, match="Impossible"):
        _alleger(source, tmp_path, 20)


def test_plus_grand_cote(tmp_path):
    Image.new("RGB", (800, 400), "red").save(tmp_path / "p.jpg")
    assert _alleger(tmp_path / "p.jpg", tmp_path, 10_000_000, ["jpg"], cote=300)[1]["apres"] == [300, 150]


def test_transparence_gardee_tant_qu_un_format_le_permet(tmp_path):
    source = _photo(tmp_path / "logo.png", alpha=True)
    sortie, bilan = _alleger(source, tmp_path, 40_000, ["jpg", "webp", "pdf"])
    assert bilan["format"] == "webp" and not bilan["blanc"] and Image.open(sortie).convert("RGBA").getpixel((0, 0))[3] < 10
    sortie, bilan = _alleger(source, tmp_path, 40_000, ["jpg"])
    assert bilan["blanc"] and min(Image.open(sortie).getpixel((0, 0))) > 230


def test_animation_refusee_et_croix(tmp_path):
    cadres = [Image.effect_noise((90, 90), 50 + i) for i in range(3)]
    cadres[0].save(tmp_path / "a.gif", save_all=True, append_images=cadres[1:])
    with pytest.raises(conversion.ErreurConversion, match="image fixe"):
        _alleger(tmp_path / "a.gif", tmp_path, 1_000_000, ["png"])

    def retiree(p):
        raise conversion.ErreurConversion("Retiré de la liste.")
    with pytest.raises(conversion.ErreurConversion, match="Retiré"):
        images.alleger_image(_photo(tmp_path / "p.png"), tmp_path, retiree, 8_000, ["jpg"])


@pytest.fixture
def client(monkeypatch):
    client = web.creer_app().test_client()
    monkeypatch.setattr(web, "TACHES", {})
    return client


def _envoyer(client, contenu, nom="été.png", **exigences):
    return client.post("/api/convert", data={"file": (io.BytesIO(contenu), nom), "exigences": json.dumps(exigences)})


def test_par_le_serveur(client, tmp_path):
    contenu = _photo(tmp_path / "p.png").read_bytes()
    for poids, nom in (50_000, "été-allegee.jpg"), (10_000_000, "été.png"):
        jid = _envoyer(client, contenu, poids=poids, formats=["jpg", "png"], cote=None).json["id"]
        fin = time.time() + 60
        while (tache := client.get(f"/api/job/{jid}").json)["status"] == "working" and time.time() < fin:
            time.sleep(0.02)
        assert tache["status"] == "done" and tache["name"] == nom and tache["page"] == "alleger" and tache["taille"] == len(contenu)
        assert len(client.get(f"/api/download/{jid}").data) == tache["size"] <= poids
        assert client.get(f"/api/apercu/{jid}/apres").mimetype == "image/webp"
        assert client.get("/api/jobs").json[-1]["bilan"] == tache["bilan"]


@pytest.mark.parametrize("change", [{"poids": 0}, {"poids": "2"}, {"poids": True}, {"formats": []}, {"formats": ["exe"]}, {"formats": [[]]},
                                    {"formats": "jpg"}, {"cote": -1}, {"cote": 1.5}, {"reduire": "non"}])
def test_exigences_invalides(client, change):
    r = _envoyer(client, b"x", **{"poids": 1000, "formats": ["jpg"], "cote": None, **change})
    assert r.status_code == 400 and "Exigences" in r.json["error"]


def test_exigences_illisibles_ou_pas_une_image(client):
    for texte in ("[", "[]", "null", "3"):
        assert client.post("/api/convert", data={"file": (io.BytesIO(b"x"), "a.png"), "exigences": texte}).status_code == 400
    r = _envoyer(client, b"bonjour", "note.txt", poids=1000, formats=["jpg"])
    assert r.status_code == 422 and "allégée" in r.json["error"]
