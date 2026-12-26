"""Logique de la page (JavaScript), lancée avec Node : la vraie file d'attente de conversion.js, avec des doublures
pour le navigateur (XMLHttpRequest, FormData) et pour les fonctions des autres scripts."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

CONVERSION = Path(__file__).resolve().parent.parent / "web" / "static" / "js" / "convertir" / "conversion.js"

ESSAI = r"""
const vm = require("vm"), fs = require("fs");
const envoyes = [];
const ctx = {
  items: [], running: 0, MAX_PARALLEL: 2, limite: null, Date,
  setState(it, etat) { it.state = etat; },
  FormData: class { append(cle, valeur) { if (cle === "file") this.fichier = valeur; } },
  XMLHttpRequest: class { constructor() { this.upload = {}; } open() {} send(fd) { envoyes.push(fd.fichier); } },
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
for (const nom of ["a.png", "b.png"]) ctx.items.push({ file: nom, target: "jpg", state: "idle" });
ctx.items.forEach((it) => ctx.start(it));
console.log(JSON.stringify(envoyes));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_chaque_fichier_envoye_une_seule_fois():
    """Deux fichiers lancés : deux envois, un par fichier. Avant, pump() reprenait le premier, encore « en file »,
    et l'envoyait deux fois (le second attendait)."""
    r = subprocess.run(["node", "-e", ESSAI, str(CONVERSION)], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["a.png", "b.png"]


COMMUN = r"""
const vm = require("vm"), fs = require("fs");
const element = () => ({ parts: {}, options: [], querySelector(s) {
  return s === '[value=""]' ? this.options.find((o) => o.valeur === "") : (this.parts[s] ||= element()); },
  append(o) { this.options.push(o); }, style: {} });
const ctx = { items: [], fmtSize: String, oublier() {}, refresh() {}, Option: class { constructor(texte, valeur) { Object.assign(this, { texte, valeur }); } } };
vm.createContext(ctx);
for (const f of process.argv.slice(1)) vm.runInContext(fs.readFileSync(f, "utf8"), ctx);
const ligne = (ext, cibles, state = "idle") => {
  const it = { ext, cibles, target: cibles[0], state, family: "image", file: { size: 1 }, el: element() };
  ctx.items.push(it);
  return it;
};
const lire = () => ctx.items.map((i) => [i.target, i.state, i.el.querySelector(".label").textContent || ""]);
ligne("heic", ["png", "jpg"]); ligne("jpg", ["png", "webp"]); ligne("heic", ["png", "jpg"], "done"); ligne("heic", ["png", "jpg"], "working");
ligne("svg", ["png"]);
ctx.toutEn("image", "jpg");
const enJpg = lire();
const nouveau = ligne("heic", ["png", "jpg"]);
ctx.suivreCommun(nouveau);
ctx.toutEn("image", "png");
console.log(JSON.stringify({ enJpg, nouveau: enJpg.length, enPng: lire() }));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_format_commun():
    """« Tout en JPG » : chaque image suit, même déjà convertie ; un JPG est laissé tel quel, une conversion en cours aussi."""
    scripts = [str(CONVERSION.with_name(n)) for n in ("fichiers.js", "communs.js")]
    r = subprocess.run(["node", "-e", COMMUN, *scripts], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    resultat = json.loads(r.stdout)
    assert resultat["enJpg"] == [["jpg", "idle", ""], ["", "idle", "Déjà en JPG, laissé tel quel"], ["jpg", "idle", "En attente"],
                                 ["png", "working", ""], ["png", "idle", ""]]
    assert [cible for cible, *_ in resultat["enPng"]] == ["png"] * 6
    assert resultat["enPng"][1][2] == "En attente"   # le JPG redevient à convertir


DETOURER = r"""
const vm = require("vm"), fs = require("fs");
const element = () => ({ parts: {}, dataset: {}, style: { setProperty() {} }, classList: { toggle() {} }, append() {}, replaceChildren() {},
  remove() {}, setAttribute() {}, querySelector(s) { return (this.parts[s] ||= element()); }, get firstElementChild() { return this.querySelector("premier"); },
  content: { firstElementChild: { cloneNode: () => element() } } });
const page = element(), envoyes = [], oublies = [];
let pendantEnvoi = () => {};
const ctx = { $: (s) => page.querySelector(s), Option: class {}, Image: class {}, fmtSize: String, prevenir() {}, zipEnCours: false, setTimeout, Date,
  FormData: class { append(cle, valeur) { this[cle] = valeur; } },
  oublier: (id) => id && oublies.push(id),
  detect: async (f) => ({ family: f.name.endsWith(".txt") ? "document" : "image", ext: "png" }),
  api: async (url, options) => {
    if (!options) return { status: "done", name: `${url}.fini`, size: 1 };
    envoyes.push(`${options.body.file.name} ${options.body.target} ${options.body.fond}`);
    const id = `t${envoyes.length}`;
    pendantEnvoi();
    return { id };
  } };
vm.createContext(ctx);
ctx.Blob = class {};
for (const script of process.argv.slice(1)) vm.runInContext(fs.readFileSync(script, "utf8"), ctx);
const atelier = vm.runInContext("detourage", ctx), detours = atelier.images, attendre = () => new Promise((r) => setTimeout(r, 30));
(async () => {
  const sortie = {};
  atelier.deposer([{ name: "a.png" }, { name: "notes.txt" }]);
  await attendre();
  sortie.depot = detours.map((i) => [i.state, i.jobId]);
  const a = detours[0];
  pendantEnvoi = () => { pendantEnvoi = () => {}; a.target = "jpg"; atelier.lancer(a); };   // autre format pendant l'envoi
  a.target = "webp"; atelier.lancer(a);
  await attendre();
  sortie.format = [a.state, a.target, a.jobId, [...oublies]];
  atelier.deposer([{ name: "b.png" }]);
  pendantEnvoi = () => atelier.retirer(detours[2]);   // retirée pendant l'envoi
  await attendre();
  sortie.retiree = [detours.length, oublies.at(-1)];
  console.log(JSON.stringify({ ...sortie, envoyes }));
})();
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_page_detourer():
    """Départ dès le dépôt, fichier qui n'est pas une image jamais envoyé, et résultat périmé (autre format choisi ou
    image retirée pendant l'envoi) oublié par le serveur au lieu de remplacer le bon."""
    r = subprocess.run(["node", "-e", DETOURER, str(CONVERSION.parent.parent / "commun" / "atelier.js"),
                        str(CONVERSION.parent.parent / "pages" / "detourer.js")], capture_output=True,
                       text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == {
        "depot": [["done", "t1"], ["error", None]],
        "format": ["done", "jpg", "t3", ["t1", "t2"]],
        "retiree": [2, "t4"],
        "envoyes": ["a.png png 1", "a.png webp 1", "a.png jpg 1", "b.png png 1"]}


ALLEGER = r"""
const vm = require("vm"), fs = require("fs");
const champs = { poids: { value: "2" }, unite: { value: "Mo" }, cote: { value: "", validity: {} }, reduire: { checked: true } };
let coches = ["jpg", "webp"];
const formulaire = { elements: champs, querySelectorAll: () => coches.map((value) => ({ value })) }, texte = {}, images = [], refaits = [];
const ctx = { $: (s) => s === "#exigences" ? formulaire : texte, atelier: () => ({ images, lancer: (i) => refaits.push(i.nom) }),
  Blob, setTimeout: (f) => f(), clearTimeout() {}, fmtSize: String };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const lire = () => { try { return ctx.exigences(); } catch (e) { return e.message; } }, sortie = [lire()];
champs.unite.value = "Ko"; champs.poids.value = "0.5"; champs.cote.value = "1920"; sortie.push(lire());
champs.cote.value = "12.5"; sortie.push(lire());
champs.cote.value = ""; champs.poids.value = ""; sortie.push(lire());
champs.poids.value = "1"; coches = []; sortie.push(lire());
// une vidéo n'est pas refaite quand un format d'image change, mais l'est quand le poids change
const e = { poids: 1, formats: ["jpg", "mp4"], cote: null, reduire: true }, sansJpg = { ...e, formats: ["mp4"] };
sortie.push(["video", "image", "pdf"].map((f) => ctx.demande(e, f) === ctx.demande(sansJpg, f)), ctx.demande(e, "video") === ctx.demande({ ...e, poids: 2 }, "video"));
// MP3 décoché : le son est refait, et aussi le MP4 qui ne contient que du son ; pas la vraie vidéo
champs.poids.value = "2"; coches = ["mp4", "mp3", "ogg"];
for (const [nom, famille, genre] of [["film", "video", "video"], ["voix", "video", "son"], ["chanson", "audio", "son"]])
  images.push({ nom, famille, file: new Blob(), demande: ctx.demande(ctx.exigences(), famille), job: { bilan: { genre } } });
coches = ["mp4", "ogg"]; formulaire.oninput(); sortie.push([...refaits]);
console.log(JSON.stringify(sortie));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_page_alleger_exigences():
    r = subprocess.run(["node", "-e", ALLEGER, str(CONVERSION.parent.parent / "pages" / "alleger.js")], capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [
        {"poids": 2_000_000, "formats": ["jpg", "webp"], "cote": None, "reduire": True},
        {"poids": 500, "formats": ["jpg", "webp"], "cote": 1920, "reduire": True},
        "Indiquez un nombre entier de pixels.", "Indiquez un poids supérieur à zéro.", "Choisissez au moins un format.",
        [True, False, True], False, ["voix", "chanson"]]


PAGE_PDF = r"""
const vm = require("vm"), fs = require("fs");
const element = () => ({ parts: {}, dataset: {}, style: { setProperty() {} }, classList: { toggle() {}, remove() {}, add() {} }, append() {}, replaceChildren() {},
  setAttribute() {}, contains: () => false, focus() {}, cloneNode: () => element(), querySelectorAll: () => [],
  querySelector(s) { return (this.parts[s] ||= element()); }, get content() { return this.querySelector("content"); } });
const racine = element(), demandes = [];
const ctx = { $: (s) => racine.querySelector(s), document: { createElement: element }, Image: class { constructor() { return element(); } }, addEventListener() {}, oublier() {},
  creation: () => ({ vider() {}, erreur: (m) => demandes.push(m), lancer: (url, d) => demandes.push(d.pages.map((p) => p.id + p.page + ":" + p.tour).join(" ")) }) };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const lire = (code) => vm.runInContext(code, ctx), clic = (nom) => ctx.$(`#${nom}-pdf`).onclick();
const ordre = () => { ctx.$("#creer-pdf").onsubmit({ preventDefault() {} }); return demandes.pop(); };
lire(`pagesPdf = [0, 1, 2, 3, 4].map((r) => pagePdf({ id: "a", nom: "a.pdf" }, r))`);
const sortie = [ordre()];
lire(`choisirPdf(pagesPdf[1]); choisirPdf(pagesPdf[3], true)`);      // plage : 1, 2 et 3
lire(`deplacerPdf(pagesPdf[2], 5)`); sortie.push(ordre());          // les trois suivent
clic("tourner"); clic("garder"); sortie.push(ordre());
lire(`choisirPdf(pagesPdf[0])`); clic("retirer"); sortie.push(ordre());
clic("annuler"); clic("annuler"); sortie.push(ordre());
clic("annuler"); clic("annuler"); sortie.push(ordre(), lire("passePdf.length"));
lire(`deplacerPdf(pagesPdf[0], 1)`); sortie.push(lire("passePdf.length"));   // posée au même endroit : rien à annuler
ctx.$("#proteger-pdf").checked = true; ctx.$("#secret-pdf").value = ""; sortie.push(ordre());
console.log(JSON.stringify(sortie));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_page_pdf_trier_et_annuler():
    r = subprocess.run(["node", "-e", PAGE_PDF, str(CONVERSION.parent.parent / "pages" / "pdf.js")], capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [
        "a0:0 a1:0 a2:0 a3:0 a4:0", "a0:0 a4:0 a1:0 a2:0 a3:0", "a1:90 a2:90 a3:90", "a2:90 a3:90",
        "a0:0 a4:0 a1:90 a2:90 a3:90", "a0:0 a1:0 a2:0 a3:0 a4:0", 0, 0,
        "Écrivez le mot de passe, ou décochez la protection."]


COUPER = r"""
const vm = require("vm"), fs = require("fs");
const element = () => ({ parts: {}, style: {}, setAttribute() {}, querySelector(s) { return (this.parts[s] ||= element()); } });
const racine = element();
const ctx = { $: (s) => racine.querySelector(s), document: {}, addEventListener() {}, creation: () => ({ vider() {} }), setTimeout() {}, clearTimeout() {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
racine.querySelector("#creer-coupe").elements = {};
const lire = (code) => vm.runInContext(code, ctx), bornes = () => lire("[coupe.debut, coupe.fin]");
const sortie = [lire(`[0, 59.99, 62.5, 600, 3723.46].map(ecrireTemps)`), lire(`["1:02,5", "62.5", "1:02:03", " 7 ", "", "abc", "1:-2", "1:2:3:4"].map(lireTemps)`)];
lire(`coupe = { duree: 60.04, debut: 0, fin: 60.04, video: false, lecteur: null }`);
for (const code of [`reglerCoupe("debut", 10)`, `reglerCoupe("fin", 5)`, `reglerCoupe("fin", 99)`, `reglerCoupe("debut", 80)`, `reglerCoupe("debut", NaN)`, `reglerCoupe("debut", -3)`]) { lire(code); sortie.push(bornes()); }
console.log(JSON.stringify(sortie));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_page_couper_temps_et_bornes():
    """Les temps écrits à la main, et un début qui reste toujours avant la fin."""
    r = subprocess.run(["node", "-e", COUPER, str(CONVERSION.parent.parent / "pages" / "couper.js")], capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    temps, lus, *bornes = json.loads(r.stdout)
    assert temps == ["0:00,0", "0:59,9", "1:02,5", "10:00,0", "1:02:03,4"]
    assert lus == [62.5, 62.5, 3723, 7, None, None, None, None]
    attendu = [[10, 60.04], [10, 10.1], [10, 60.04], [59.94, 60.04], [59.94, 60.04], [0, 60.04]]
    assert [[round(v, 2) for v in b] for b in bornes] == attendu


FERMETURE = r"""
const vm = require("vm"), fs = require("fs");
const ecoute = {}, ctx = { items: [], assets: [], ateliers: [], ficheTexte: {}, ficheSt: {}, api: () => Promise.resolve([]), addEventListener(nom, f) { ecoute[nom] = f; } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const previent = () => { let oui = false; ecoute.beforeunload({ preventDefault() { oui = true; } }); return oui; };
const sorties = [previent()];
ctx.ficheTexte.corrige = true; sorties.push(previent());
ctx.ficheTexte.corrige = false; ctx.ficheSt.corrige = true; sorties.push(previent());
console.log(JSON.stringify(sorties));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_fermer_l_onglet_previent_si_un_texte_est_corrige():
    r = subprocess.run(["node", "-e", FERMETURE, str(CONVERSION.parent.parent / "commun" / "reprise.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [False, True, True]
