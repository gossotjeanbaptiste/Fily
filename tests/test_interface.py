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
const ctx = { items: [], fmtSize: String, oublier() {}, refresh() {}, rendreVignette() {}, Option: class { constructor(texte, valeur) { Object.assign(this, { texte, valeur }); } } };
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


FOND = r"""
const vm = require("vm"), fs = require("fs");
const menu = { options: ["jpg", "webp"], value: "jpg", append(o) { this.options.push(o.valeur); },
  querySelector: () => ({ remove() { menu.options = menu.options.filter((o) => o !== "png"); } }) };
const ctx = { communs: { image: "webp" }, fmtSize: String, refresh() {}, oublier() {}, rendreVignette() {},
  Option: class { constructor(texte, valeur) { this.valeur = valeur; } } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const it = { ext: "png", family: "image", cibles: ["jpg", "webp"], target: "jpg", state: "done", file: { size: 1 },
  el: { querySelector: (s) => (s === "select" ? menu : { style: {} }) } };
ctx.setState = (i, etat) => { i.state = etat; };
const etats = [], noter = () => etats.push([it.target, it.state, menu.options.join(), it.resume, ctx.communs.image]);
ctx.enleverFond(it, true); noter();
it.state = "done"; ctx.choisir(it, "jpg"); noter();
ctx.enleverFond(it, false); noter();
ctx.enleverFond(it, true); ctx.enleverFond(it, false); noter();
console.log(JSON.stringify(etats));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_case_enlever_le_fond():
    """Cochée sur un PNG : sortie PNG ajoutée et choisie. Décochée : elle disparaît, retour au format d'avant."""
    r = subprocess.run(["node", "-e", FOND, str(CONVERSION.with_name("fichiers.js"))], capture_output=True, text=True,
                       encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [["png", "idle", "jpg,webp,png", "", ""], ["jpg", "idle", "jpg,webp,png", "fond blanc", ""],
                                    ["jpg", "idle", "jpg,webp", "", ""], ["jpg", "idle", "jpg,webp", "", ""]]
