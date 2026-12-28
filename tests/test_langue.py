"""Fily en anglais : aucun texte oublié, et rien d'autre de changé."""
import ast
import re
import subprocess
from pathlib import Path

import pytest
from PIL import Image

import conversion.infos
import detection
import icone_tache
import langue
import parametres
import web

RACINE = Path(__file__).resolve().parent.parent
LOCAL = {"base_url": "http://127.0.0.1:47815"}
ACCENT = re.compile(r"[À-ÖØ-öø-ÿœ]")
FRANCAIS = re.compile(r"[À-ÖØ-öø-ÿœ«»]|\b(le|les|des|du|une|est|sont|dans|pour|avec|sans|votre|vos|fichiers?|ce|cette|pas|et|ou|aucune?|qui|sur|vers|par|au|aux)\b")
# textes du code qui ne sont pas de l'interface : ils ressemblent à une phrase, mais se lisent par un programme ou dans le journal
SCRIPTS_A_PART = re.compile(r"""[#.\[/\n]|\((max|prefers)|Content-Type$|Files$|Mo$|Escape$|Enter$|Delete$|Backspace$|Notification$|(btn|row|panel|paste-note|enregistre|zone-retouche)\b|calc\(|cubic|translate|var\(""")
MESSAGES_A_PART = {"Fily", "Bibliothèques .NET (fily-unreal)", "numéro", "liste à puces", "données coupées", "recul avant le début", "erreur sans détail", "pages perdues",
                   "À", "le", "-sans-fond", "utf-16-le", "sans-infos.{0}", "{0}-fichiers", "fichiers", "fichier", "fichier.{0}", "{0}-sans-fond.{1}", "{0}-sans-infos.{1}",
                   "Conversion vers %s", "Téléchargement en %s", "ffmpeg vers %s : %s", "Lecture de Windows : %s", "Mise à jour : %s", "Mise à jour",
                   "empreinte SHA-256 différente : fichier corrompu ou modifié", "empreinte SHA-256 différente : fichier corrompu ou modifié, installation annulée", "Paramètre {0} invalide."}


@pytest.fixture
def anglais(monkeypatch):
    monkeypatch.setattr(langue, "courante", lambda: "en")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(web, "TACHES", {})
    return web.creer_app().test_client()


def _textes_pages(client):
    """Les textes des deux pages servies en français, sauf les noms de formats (sans minuscule)."""
    for adresse in ("/", "/licences/"):
        html = client.get(adresse, **LOCAL).get_data(as_text=True)
        for debut, fin in sorted(langue._morceaux_html(html)):
            texte = " ".join(html[debut:fin].split())
            if re.search(r"[a-zà-ÿ]", re.sub(r"<[^>]+>", "", texte)) and (adresse == "/" or FRANCAIS.search(texte)) and not texte.startswith("Whisper ("):
                yield texte


def _textes_scripts():
    def voir(source, litteraux):
        for debut, fin, dedans in litteraux:
            texte = source[debut:fin]
            nu = re.sub(r"\$\{.*\}", "", texte, flags=re.S)
            if texte.startswith("<"):
                nu = re.sub(r"<[^>]*>|\$\{[^}]*\}", "", texte)
                phrase = re.search(r"[a-zA-Z]{3}", re.sub(r"[^>]*>", "", nu))
            else:
                phrase = ACCENT.search(texte) or re.search(r"(?<= )(sur|vers|et|ou|de|par|avant|après)\b", re.sub(r"\$\{[^{}]*\}", "", texte)) or re.search(r"[A-Za-z]{2,} [a-z]{2,}", nu) or re.match(r"[A-Z][a-z]", texte) or (dedans and re.search(r"(^|[\s,.])[a-zA-Z]+\b", nu))
            if texte in langue._catalogue("scripts") or (phrase and not SCRIPTS_A_PART.match(texte)):
                yield texte
            else:
                yield from voir(source, dedans)

    for fichier in sorted((RACINE / "web" / "static" / "js").rglob("*.js")):
        source = fichier.read_text(encoding="utf-8")
        yield from voir(source, langue._litteraux_js(source)[0])


def _textes_messages():
    """Les phrases écrites dans le code Python, variables numérotées, et celles de fily-unreal."""
    for fichier in sorted((RACINE / "src").rglob("*.py")):
        if fichier.parent.name == "langue":
            continue
        arbre, vus = ast.parse(fichier.read_text(encoding="utf-8")), set()
        for n in ast.walk(arbre):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr):
                vus.add(getattr(n.body[0], "value", None))   # documentation
            if n in vus or not isinstance(n, (ast.JoinedStr, ast.Constant)):
                continue
            if isinstance(n, ast.JoinedStr):
                vus.update(v for v in n.values if isinstance(v, ast.Constant))
                rang, texte = 0, ""
                for v in n.values:
                    texte += v.value if isinstance(v, ast.Constant) else f"{{{rang}}}"
                    rang += not isinstance(v, ast.Constant)
            else:
                texte = n.value if isinstance(n.value, str) else ""
            if texte.startswith(("\n", "<")) or "\\" in texte or not (FRANCAIS.search(texte) or re.match(r"[A-Z{][^\n]* [a-z]{2,}.*\.$", texte)):
                continue
            yield texte.strip()
    yield from ("De :", "À :", "Date :", "Ouvrir Fily", "Quitter Fily", "E-mail sans sujet", "Sans titre")
    yield from (*conversion.infos.NOMS.values(), *detection.NON_PRIS_EN_CHARGE.values(), *(f["nom"] for f in parametres.DEFAUT["favoris"]))
    for texte in re.findall(r'"([^"\n]+)"', (RACINE / "outils-unreal" / "Program.cs").read_text(encoding="utf-8")):
        if re.match(r"[A-ZÀ-Ü]\S* .*(\.|\{.*\})$", texte):
            yield re.sub(r"\{.*\}", "{0}", texte)


def test_rien_a_traduire_en_plus(client):
    """Un texte ajouté à Fily sans sa traduction fait échouer ce test : l'écrire dans web/langues/en."""
    trouves = {"pages": _textes_pages(client), "scripts": _textes_scripts(), "messages": (t for t in _textes_messages() if t not in MESSAGES_A_PART)}
    for nom, textes in trouves.items():
        manquants = [t for t in dict.fromkeys(textes) if langue._anglais(nom, t) == t and t not in langue._catalogue(nom)]
        assert not manquants, f"{nom}.txt : " + "\n".join(manquants)


def test_catalogues_propres():
    for nom in ("pages", "scripts", "messages"):
        for fr, en in langue._catalogue(nom).items():
            assert en.strip() and not re.search("[—·]", en), en
            assert not FRANCAIS.search(re.sub(r"\$\{[^}]*\}|<[^>]+>|\bdes\b", "", en)), en
            assert sorted(re.findall(r"</?\w+", fr)) == sorted(re.findall(r"</?\w+", en)), en   # mêmes balises
            if nom != "scripts":
                assert set(re.findall(r"\{\d\}", fr)) == set(re.findall(r"\{\d\}", en)), en


@pytest.mark.parametrize("adresse", ["/", "/licences/"])
def test_page_anglaise(client, anglais, adresse):
    """Plus un mot de français, et les mêmes balises : seuls les textes ont changé."""
    html = client.get(adresse, **LOCAL).get_data(as_text=True).replace("(small et large", "(small, large")   # nom d'un modèle
    assert '<html lang="en">' in html
    sans = re.sub(r"<!--.*?-->|<(script|style|svg)\b.*?</\1>", "", html, flags=re.S)
    textes = re.findall(r">([^<]+)<", sans) + re.findall(r'\s(?:aria-label|title|placeholder|alt)="([^"]+)"', sans)
    restes = [t.strip() for t in textes if FRANCAIS.search(t) and t.strip() != "Français"]
    assert not restes
    langue.courante = lambda: "fr"   # remis par la fixture
    fr = client.get(adresse, **LOCAL).get_data(as_text=True).replace("(small et large", "(small, large")
    noms = lambda h: re.findall(r'<(\w+)|\s((?:id|name|class|data-\w+|href)="[^"]*")', re.sub(r"data-cherche=\"[^\"]*\"", "", h))   # noqa: E731
    assert sorted(noms(html)) == sorted(noms(fr))


def test_options_avec_valeur():
    """Une option sans value prend son texte pour valeur : traduite, elle dirait autre chose au serveur."""
    for page in (RACINE / "web" / "templates").rglob("*.html"):
        for texte in re.findall(r"<option>([^<]+)<", page.read_text(encoding="utf-8")):
            assert langue._anglais("pages", texte) == texte, f"{page.name} : {texte}"


def test_scripts_anglais_valides(tmp_path):
    """Chaque script traduit reste du JavaScript, et change si le français en portait."""
    change = 0
    for fichier in (RACINE / "web" / "static" / "js").rglob("*.js"):
        source = fichier.read_text(encoding="utf-8")
        traduit = langue.script(source)
        change += traduit != source
        (tmp_path / fichier.name).write_text(traduit, encoding="utf-8")
        assert subprocess.run(["node", "--check", str(tmp_path / fichier.name)], capture_output=True).returncode == 0, fichier.name
        for debut, fin, _ in langue._litteraux_js(traduit)[0]:
            nu = re.sub(r"\$\{.*\}|<[^>]+>", "", traduit[debut:fin], flags=re.S)
            assert not ACCENT.search(nu), nu
    assert change > 20


def test_litteraux_js():
    source = 'a = /["\\/]/.test("x\\"y") ? `n ${b ? "un" : `deux ${c}`} fin` : d / 2; // "non"\n/* "non" */ e = \'z\';'
    trouves = langue._litteraux_js(source)[0]
    assert [source[d:f] for d, f, _ in trouves] == ['x\\"y', 'n ${b ? "un" : `deux ${c}`} fin', "z"]
    assert [source[d:f] for d, f, _ in trouves[1][2]] == ["un", "deux ${c}"]


def test_messages_a_variables(anglais):
    assert langue.message("Impossible de descendre sous 1,5 Mo sans trop abîmer la vidéo. Autorisez la réduction des dimensions.") == \
        "Cannot go below 1.5 MB without damaging the video too much. Allow the dimensions to be reduced."
    assert langue.message("Conversion PNG vers MP3 non prise en charge.") == "Conversion from PNG to MP3 not supported."
    assert langue.message("photo de vacances.png") == "photo de vacances.png"


def test_reponses(client, anglais, monkeypatch):
    """Les messages changent, pas les noms de fichiers : une tâche nommée comme un message garde son nom."""
    web.TACHES["t"] = {"status": "error", "name": "Le site ne répond pas.", "error": "Le site ne répond pas.", "source": "Lieu", "page": None, "debut": 0}
    t = client.get("/api/job/t", **LOCAL).json
    assert (t["name"], t["error"]) == ("Le site ne répond pas.", "The site is not responding.")
    assert client.post("/api/pdf/creer", json={}, **LOCAL).json["error"] == "Unreadable request."
    d = client.post("/api/detect", data={"name": "a.docx", "taille": "3"}, **LOCAL)
    assert not FRANCAIS.search(d.get_data(as_text=True))


def test_scripts_servis_selon_la_langue(client, monkeypatch):
    url = "/static/js/commun/outils.js"
    fr = client.get(url, **LOCAL)
    monkeypatch.setattr(langue, "courante", lambda: "en")
    en = client.get(url, headers={"If-None-Match": fr.headers["ETag"]}, **LOCAL)
    assert en.status_code == 200 and '"Subtitles"' in en.get_data(as_text=True) and "javascript" in en.content_type
    assert client.get(url, headers={"If-None-Match": en.headers["ETag"]}, **LOCAL).status_code == 304
    assert client.get("/static/js/rien.js", **LOCAL).status_code == client.get("/static/../../fily.py.js", **LOCAL).status_code == 404


def test_choix_de_la_langue(client, monkeypatch, tmp_path):
    """Vide au premier lancement : celle de Windows ; puis celle choisie, menu de l'icône compris."""
    from langue.courante import courante
    monkeypatch.setattr(parametres, "FICHIER", tmp_path / "parametres.json")
    monkeypatch.setattr(langue, "courante", courante)
    monkeypatch.setattr(langue, "_de_windows", lambda: "en")
    refaits = []
    monkeypatch.setitem(icone_tache.ICONE, "objet", type("Icone", (), {"update_menu": lambda self: refaits.append(langue.message("Quitter Fily"))})())
    lire = lambda: client.get("/api/parametres", **LOCAL).json   # noqa: E731
    assert lire()["langue"] == "en" and lire()["favoris"][0]["nom"] == "Video for Discord"
    assert client.post("/api/parametres", json={"langue": "fr"}, **LOCAL).json["langue"] == "fr"
    assert lire()["favoris"][0]["nom"] == "Vidéo pour Discord" and refaits == ["Quitter Fily"]
    # la page anglaise enregistre toute la liste : les favoris fournis restent traduisibles, celui de l'utilisateur garde son nom
    client.post("/api/parametres", json={"langue": "en"}, **LOCAL)
    recus = lire()["favoris"]
    client.post("/api/parametres", json={"favoris": [recus[0], {**recus[1], "nom": "Holiday"}]}, **LOCAL)
    assert [f["nom"] for f in lire()["favoris"]] == ["Video for Discord", "Holiday"]
    client.post("/api/parametres", json={"langue": "fr"}, **LOCAL)
    assert [f["nom"] for f in lire()["favoris"]] == ["Vidéo pour Discord", "Holiday"]
    assert client.post("/api/parametres", json={"langue": "de"}, **LOCAL).status_code == 400


def test_json_converti_rendu_tel_quel(client, anglais, tmp_path):
    """Un fichier JSON de l'utilisateur n'est pas une réponse de Fily : pas un octet ne change."""
    sortie = tmp_path / "a.json"
    sortie.write_text('{"error": "Le site ne répond pas."}', encoding="utf-8")
    web.TACHES["t"] = {"status": "done", "name": "a.json", "out": sortie, "page": None, "debut": 0}
    r = client.get("/api/download/t", **LOCAL)
    assert r.status_code == 200 and r.data == sortie.read_bytes()


def test_infos_cachees_en_anglais(anglais, tmp_path):
    """Ces deux textes de Fily se mêlent aux valeurs lues dans la photo, que la réponse ne traduit pas."""
    exif = Image.Exif()
    exif[0x8769], exif[0x8825] = {0x927C: b"fabricant"}, {6: 35.0}   # altitude seule
    Image.new("RGB", (9, 9)).save(tmp_path / "a.jpg", exif=exif)
    with Image.open(tmp_path / "a.jpg") as image:
        trouve = conversion.infos._lire_exif(image.getexif())
    assert set(trouve) == {"appareil", "lieu"} and not FRANCAIS.search(str(list(trouve.values())))
