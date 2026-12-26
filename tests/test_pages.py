"""Pages Texte, Sous-titres, Identifier, PDF et Couper, et leur suivi commun : leurs vrais scripts, lancés avec Node dans un
faux navigateur (éléments, serveur et questions imités)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).resolve().parent.parent / "web" / "static" / "js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node absent")

NAVIGATEUR = r"""
const vm = require("vm"), fs = require("fs");
class El {   // querySelector rend toujours le même élément pour un même sélecteur : pas besoin du HTML
  constructor(tag = "div") {
    const noms = new Set();
    Object.assign(this, { tag, children: [], parts: {}, attrs: {}, dataset: {}, texte: "", isConnected: true, style: { setProperty() {} } });
    this.classList = { add: (c) => noms.add(c), remove: (...c) => c.forEach((n) => noms.delete(n)), contains: (c) => noms.has(c), toggle: (c, oui) => (oui ? noms.add(c) : noms.delete(c)) };
  }
  get textContent() { return this.texte + this.children.map((c) => c.textContent).join(""); }
  set textContent(v) { this.texte = String(v); this.children = []; }
  set innerHTML(v) { throw new Error("innerHTML interdit ici"); }
  get content() { return this; }
  get firstElementChild() { return this; }
  cloneNode() { return new El(this.tag); }
  append(...els) { for (const e of els) { e.parent = this; this.children.push(e); } }
  replaceChildren(...els) { this.texte = ""; this.children = []; this.append(...els); }
  remove() { this.isConnected = false; if (this.parent) this.parent.children = this.parent.children.filter((e) => e !== this); }
  setAttribute(nom, v) { this.attrs[nom] = v; }
  contains() { return false; }
  focus() {}
  closest(s) { return this.querySelector(`closest ${s}`); }
  querySelector(s) { return (this.parts[s] ||= new El()); }
  querySelectorAll(tag) { return [...this.children, ...Object.values(this.parts)].flatMap((e) => [...(e.tag === tag ? [e] : []), ...e.querySelectorAll(tag)]); }
  pause() { this.joue = false; }
  play() { this.joue = true; return Promise.resolve(); }
}
const page = new El(), $ = (s) => page.querySelector(s);
const demandes = [], oublies = [], questions = [], attentes = [], ecoute = {};
const serveur = {}, travaux = {};   // adresse : réponse, ou fonction qui la donne ; travaux : états successifs de /api/job
let oui = true, numero = 0, copie = null;
async function repondre(url, opts = {}) {
  const corps = opts.body?.champs || (opts.body && JSON.parse(opts.body));
  if (opts.method === "POST") demandes.push([url, corps]);
  if (url.startsWith("/api/job/")) { const suite = travaux[url.slice(9)] || [{ status: "done", name: "resultat", size: 5, source: "s" }]; return suite.length > 1 ? suite.shift() : suite[0]; }
  const r = serveur[url];
  return typeof r === "function" ? r(corps) : r ?? { id: `j${++numero}` };
}
const ctx = { $, page, console, ateliers: [], SYNONYMES: ["jpeg"], navigator: { language: "fr-FR", clipboard: { writeText: async (t) => { copie = t; } } },
  document: { createElement: (t) => new El(t), activeElement: null, querySelectorAll: (s) => (s.includes(" ") ? $(s.split(" ")[0]).querySelectorAll(s.split(" ")[1]) : []) },
  Image: class extends El { constructor() { super("img"); } }, Option: class extends El { constructor(texte, value) { super("option"); Object.assign(this, { texte, value }); } },
  FormData: class { constructor() { this.champs = {}; } append(cle, v) { this.champs[cle] = v.name || v; } },
  api: async (url, opts) => { const r = await repondre(url, opts); if (r.error && !r.status) throw new Error(r.error); return r; },
  fetch: async (url, opts) => { const r = await repondre(url, opts); return { ok: !r.error, json: async () => r }; },
  oublier: (id) => { if (id) oublies.push(id); }, prevenir() {}, fmtSize: (n) => `${n} o`, placeFile: (n) => `En attente, ${n} devant`,
  confirm: (q) => { questions.push(q); return oui; }, URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} },
  setTimeout: (f, ms) => { if (ms === 300) attentes.push(ctx.voir?.()); return ms <= 300 ? setImmediate(f) : 0; }, clearTimeout: clearImmediate,
  addEventListener: (nom, f) => { ecoute[nom] = f; }, detect: async (f) => f.lu };
vm.createContext(ctx);
const lire = (code) => vm.runInContext(code, ctx);
const fini = async () => { for (let i = 0; i < 60; i++) await new Promise(setImmediate); };
const envoyer = (s) => $(s).onsubmit({ preventDefault() {} });
const suivi = (s) => ({ texte: $(s).children[0].textContent, visible: !$(s).hidden, lien: $(s).children[2].hidden ? null : $(s).children[2].href, erreur: $(s).classList.contains("error") });
const charger = (...noms) => noms.forEach((nom) => vm.runInContext(fs.readFileSync(process.argv[1] + "/" + nom, "utf8"), ctx, { filename: nom }));
const rendre = (v) => console.log(JSON.stringify(v));
"""


def _node(essai):
    r = subprocess.run(["node", "-e", f"{NAVIGATEUR}\n(async () => {{ {essai} }})().catch((e) => {{ console.error(e); process.exit(1); }});", str(JS)],
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_suivi_d_une_creation():
    """File d'attente, avancement, lien ; puis « Arrêter », une erreur, et une demande qui remplace la précédente."""
    r = _node(r"""
    charger("commun/creation.js");
    ctx.voir = () => [$("#b").children[0].textContent, $("#b").children[1].children[0].style.width, $("#b").children[3].hidden];
    const c = lire(`const c = creation($("#b"), "Fily : essai"); c`), sortie = { depart: $("#b").hidden };
    travaux.j1 = [{ status: "working", attente: 2 }, { status: "working", progress: null }, { status: "working", progress: 0.42 }, { status: "done", name: "a.pdf", size: 9 }];
    await c.lancer("/api/x", { a: 1 });
    Object.assign(sortie, { attentes: [...attentes], fin: suivi("#b"), nom: $("#b").children[2].attrs.download, demande: demandes[0] });
    travaux.j2 = [{ status: "error", error: "Disque plein." }];
    await c.lancer("/api/x", {});
    sortie.erreur = suivi("#b"); sortie.oublie = [...oublies];
    travaux.j3 = [{ status: "working", progress: 0.1 }];   // ne finit jamais
    const jamais = c.lancer("/api/x", {});
    await fini(); sortie.occupe = lire("ateliers[0].images[0].state"); $("#b").children[3].onclick(); await jamais;
    sortie.arret = suivi("#b"); sortie.arrete = oublies.at(-1);
    serveur["/api/lent"] = () => new Promise((r) => { ctx.repondLent = r; });
    const lent = c.lancer("/api/lent", {}); await fini(); $("#b").children[3].onclick(); ctx.repondLent({ id: "tard" }); await lent;
    sortie.tard = oublies.at(-1);
    serveur["/api/non"] = { error: "Demande illisible." };
    await c.lancer("/api/non", {}); sortie.refus = suivi("#b");
    rendre(sortie);""")
    assert r["depart"] and r["demande"] == ["/api/x", {"a": 1}] and r["nom"] == "a.pdf"
    assert r["attentes"] == [["En attente, 2 devant", "", False], ["Création… ", "", False], ["Création… 42 %", "42%", False]]
    assert r["fin"] == {"texte": "a.pdf est prêt, 9 o", "visible": True, "lien": "/api/download/j1", "erreur": False}
    assert r["erreur"] == {"texte": "Disque plein.", "visible": True, "lien": None, "erreur": True}
    assert r["oublie"] == ["j1"] and r["occupe"] == "working"
    assert not r["arret"]["visible"] and r["arrete"] == "j3" and r["tard"] == "tard"   # arrêté pendant l'envoi : le serveur l'oublie
    assert r["refus"]["texte"] == "Demande illisible." and r["refus"]["erreur"]


TEXTE = r"""
charger("commun/creation.js", "pages/texte.js");
serveur["/api/texte/langues"] = [{ code: "en-US", nom: "Anglais" }, { code: "fr-FR", nom: "Français" }];
let recus = 0;
serveur["/api/pdf/ajouter"] = () => ({ id: `f${++recus}`, pages: [[1, 1], [1, 1]] });
for (const j of ["j1", "j2", "j3", "j4", "j5"]) serveur[`/api/texte/lu/${j}`] = [{ texte: "Un <b>", deja: false }, { texte: "Deux", deja: true }];
const zones = () => $("#pages-texte").querySelectorAll("textarea"), ouvrir = async (nom) => { lire("ouvrirTexte")({ name: nom }); await fini(); };
const corriger = (i, v) => { zones()[i].value = v; zones()[i].oninput(); };
"""


def test_page_texte_lire_corriger_creer():
    r = _node(TEXTE + r"""
    await ouvrir("scan.pdf");
    const sortie = { lues: zones().map((z) => z.value), langue: $("#langue-texte").value, notes: $("#pages-texte").children.map((b) => b.children[1].textContent), visible: !$("#travail-texte").hidden };
    corriger(1, " Deux corrigé ");
    $("#format-texte").value = "docx"; envoyer("#creer-texte"); await fini();
    sortie.demandes = [...demandes]; sortie.fin = suivi("#creation-texte");
    await $("#copier-texte").onclick({ currentTarget: $("#copier-texte") }); sortie.copie = copie; sortie.bouton = $("#copier-texte").textContent;
    corriger(0, "Un"); sortie.apresCorrection = suivi("#creation-texte").visible;   // le fichier créé n'est plus à jour
    rendre(sortie);""")
    assert r["lues"] == ["Un <b>", "Deux"] and r["langue"] == "fr-FR" and r["visible"]
    assert r["notes"][0] == "" and "pas dans le PDF" in r["notes"][1]
    assert r["demandes"] == [["/api/pdf/ajouter", {"file": "scan.pdf"}], ["/api/texte/lire", {"id": "f1", "langue": "fr-FR"}],
                             ["/api/texte/creer", {"id": "f1", "lu": "j1", "textes": ["Un <b>", " Deux corrigé "], "format": "docx"}]]
    assert r["fin"]["lien"] == "/api/download/j2" and not r["apresCorrection"]
    assert r["copie"] == "Un <b>\n\nDeux corrigé" and r["bouton"] == "Texte copié"


def test_page_texte_ne_perd_pas_les_corrections():
    r = _node(TEXTE + r"""
    const langue = async (code) => { $("#langue-texte").onfocus({ target: $("#langue-texte") }); $("#langue-texte").value = code; $("#langue-texte").onchange({ target: $("#langue-texte") }); await fini(); };
    await ouvrir("a.pdf"); corriger(0, "Corrigé"); oui = false;
    await langue("en-US"); await ouvrir("b.pdf");
    const sortie = { refus: [$("#langue-texte").value, zones()[0].value, demandes.length, questions.length, oublies.length] };
    oui = true; await langue("en-US");
    sortie.relu = [demandes.at(-1), zones()[0].value, lire("ficheTexte.corrige")];
    await ouvrir("b.pdf"); sortie.autre = [questions.length, lire("ficheTexte.id"), oublies.includes("f1"), $("#nom-texte").textContent];
    rendre(sortie);""")
    assert r["refus"] == ["fr-FR", "Corrigé", 2, 2, 0]
    assert r["relu"] == [["/api/texte/lire", {"id": "f1", "langue": "en-US"}], "Un <b>", False]
    assert r["autre"] == [3, "f2", True, "b.pdf"]


def test_page_texte_refus_et_fichier_remplace():
    r = _node(TEXTE + r"""
    const sortie = {}, note = () => [$("#note-texte").textContent, $("#tete-texte").classList.contains("error")];
    const normal = serveur["/api/pdf/ajouter"], langues = serveur["/api/texte/langues"];
    serveur["/api/texte/langues"] = []; await ouvrir("a.pdf"); sortie.sansLangue = note();
    serveur["/api/texte/langues"] = langues;   // installée depuis : nouvel essai sans recharger la page
    serveur["/api/pdf/ajouter"] = { error: "Ce PDF est protégé.", protege: true }; await ouvrir("a.pdf"); sortie.protege = note();
    serveur["/api/pdf/ajouter"] = { error: "Fichier abîmé." }; await ouvrir("a.pdf"); sortie.abime = note();
    let lent; serveur["/api/pdf/ajouter"] = () => new Promise((r) => { lent = r; }); await ouvrir("lent.pdf");
    serveur["/api/pdf/ajouter"] = normal; await ouvrir("vite.pdf"); lent({ id: "vieux", pages: [[1, 1]] }); await fini();
    sortie.garde = [lire("ficheTexte.id"), $("#nom-texte").textContent, oublies.includes("vieux"), note()];
    ecoute.pagehide({ persisted: false }); sortie.ferme = oublies.includes("f1");
    rendre(sortie);""")
    assert "aucune langue" in r["sansLangue"][0] and "mot de passe" in r["protege"][0]
    assert r["sansLangue"][1] and r["protege"][1] and r["abime"] == ["Fichier abîmé.", True]
    assert r["garde"] == ["f1", "vite.pdf", True, ["2 pages", False]] and r["ferme"]


SOUS_TITRES = r"""
serveur["/api/couper/ajouter"] = { id: "f1", duree: 3725, definition: [64, 64] };
serveur["/api/sous-titres/lus/j1"] = { langue: "de", lignes: [{ debut: 0, fin: 1.5, texte: "Un" }, { debut: 3600, fin: 3661.9, texte: "Deux" }] };
const modele = $("#options-st [name=modele-st]:checked"); modele.value = "rapide";
$("#langue-st").value = "auto";
const choixSt = Object.fromEntries(Object.entries({ format: "video", taille: "6", couleur: "blanc", fond: "contour", position: "bas" }).map(([nom, value]) => [nom, { value }])); $("#creer-st").elements = choixSt;

charger("commun/creation.js", "pages/sous-titres.js");
const champs = () => $("#lignes-st").querySelectorAll("input"), ouvrir = async (nom) => { lire("ouvrirSt")({ name: nom }); await fini(); };
"""


def test_page_sous_titres_ecouter_corriger_creer():
    r = _node(SOUS_TITRES + r"""
    await ouvrir("film.mp4");
    const sortie = { note: $("#note-st").textContent, video: $("#format-st option[value=video]").disabled, pret: !$("#options-st button").disabled };
    envoyer("#options-st"); await fini();
    sortie.temps = $("#lignes-st").children.map((li) => li.children[0].textContent);
    champs()[1].value = "Deux corrigé"; champs()[1].oninput();
    envoyer("#creer-st"); await fini(); sortie.demandes = demandes.slice(1); sortie.fin = suivi("#creation-st").lien;
    oui = false; envoyer("#options-st"); await ouvrir("autre.mp4"); sortie.garde = [champs()[1].value, demandes.length, questions.length, lire("ficheSt.id")];
    sortie.telecharge = $("#options-st [value=rapide]").closest("label").querySelector(".a-telecharger").hidden;
    rendre(sortie);""")
    assert r["note"] == "Durée : 1:02:05" and not r["video"] and r["pret"] and r["telecharge"]
    assert r["temps"] == ["00:00 à 00:01", "1:00:00 à 1:01:01"]
    lignes = [{"debut": 0, "fin": 1.5, "texte": "Un"}, {"debut": 3600, "fin": 3661.9, "texte": "Deux corrigé"}]
    assert r["demandes"] == [["/api/sous-titres/ecouter", {"id": "f1", "langue": "auto", "modele": "rapide"}],
                             ["/api/sous-titres/creer", {"id": "f1", "lignes": lignes, "langue": "de", "format": "video", "style": None}]]
    assert r["fin"] == "/api/download/j2" and r["garde"] == ["Deux corrigé", 3, 2, "f1"]


def test_page_sous_titres_son_silence_et_refus():
    r = _node(SOUS_TITRES + r"""
    const option = $("#format-st option[value=video]"), sortie = {}; option.selected = true;
    serveur["/api/couper/ajouter"] = { id: "f1", duree: 60, definition: null }; await ouvrir("voix.mp3");
    sortie.son = [option.disabled, option.hidden, choixSt.format.value, $("#format-st option[value=incruste]").disabled];
    serveur["/api/sous-titres/lus/j1"] = { langue: "fr", lignes: [] }; envoyer("#options-st"); await fini();
    sortie.silence = [suivi("#ecoute-st").texte, suivi("#ecoute-st").erreur, $("#travail-st").hidden];
    serveur["/api/couper/ajouter"] = { error: "Déposez une vidéo ou un son." }; await ouvrir("a.pdf");
    sortie.refus = [$("#note-st").textContent, $("#options-st").classList.contains("error"), $("#options-st button").disabled, oublies.includes("f1")];
    let lent; serveur["/api/couper/ajouter"] = () => new Promise((r) => { lent = r; }); await ouvrir("lent.mp4");
    serveur["/api/couper/ajouter"] = { id: "f3", duree: 1, definition: [1, 1] }; await ouvrir("vite.mp4"); lent({ id: "vieux" }); await fini();
    sortie.garde = [lire("ficheSt.id"), oublies.includes("vieux"), option.disabled];
    ecoute.pagehide({ persisted: false }); sortie.ferme = oublies.at(-1);
    rendre(sortie);""")
    assert r["son"] == [True, True, "srt", True]
    assert r["silence"] == ["Aucune parole trouvée dans ce fichier.", True, True]
    assert r["refus"] == ["Déposez une vidéo ou un son.", True, True, True]
    assert r["garde"] == ["f3", True, False] and r["ferme"] == "f3"


def test_page_sous_titres_incrustes():
    """L'aperçu suit la ligne où l'on écrit et les réglages ; une réponse dépassée ne remplace pas la bonne."""
    r = _node(SOUS_TITRES + r"""
    const vues = [], avant = ctx.fetch; let reponse = async () => ({ ok: true, blob: async () => "image" });
    ctx.fetch = async (url, o) => (url === "/api/sous-titres/apercu" ? (vues.push(JSON.parse(o.body)), reponse()) : avant(url, o));
    await ouvrir("plage.mp4"); envoyer("#options-st"); await fini();
    const sortie = { avant: [vues.length, $("#style-st").hidden, $("#lancer-st").textContent] };
    choixSt.format.value = "incruste"; $("#creer-st").oninput(); await fini(); sortie.vue = [vues.at(-1), $("#dit-vue-st").textContent, $("#vue-st").hidden, $("#lancer-st").textContent];
    champs()[1].onfocus(); champs()[1].value = "Deux !"; champs()[1].oninput(); choixSt.couleur.value = "jaune"; $("#creer-st").oninput(); await fini(); sortie.suite = [vues.length, vues.at(-1).ligne.texte, vues.at(-1).style.couleur];
    reponse = async () => ({ ok: false, json: async () => ({ error: "Plus là." }) }); $("#creer-st").oninput(); await fini(); sortie.erreur = $("#dit-vue-st").textContent;
    envoyer("#creer-st"); await fini(); sortie.demande = demandes.at(-1)[1].style;
    rendre(sortie);""")
    style = {"taille": 6, "couleur": "blanc", "fond": "contour", "position": "bas"}
    assert r["avant"] == [0, True, "Créer la vidéo"]
    assert r["vue"][0] == {"id": "f1", "ligne": {"debut": 0, "fin": 1.5, "texte": "Un"}, "style": style} and r["vue"][1].startswith("plage.mp4, aperçu à 00:00") and r["vue"][2:] == [False, "Créer la vidéo"]
    assert r["suite"] == [2, "Deux !", "jaune"] and r["erreur"] == "Plus là." and r["demande"] == {**style, "couleur": "jaune"}


def test_page_identifier_garde_seulement_ce_qui_est_decoche():
    r = _node(r"""
    charger("commun/creation.js", "pages/identifier.js");
    const photo = { ext: "jpg", declared: "jpg", family: "image", targets: ["png", "jpeg", "jpg"], mismatch: false };
    const infos = ["lieu", "auteur", "date"].map((cle) => ({ cle, nom: cle, valeur: `<b>${cle}</b>` }));
    serveur["/api/infos/ajouter"] = { id: "f1", infos, remarque: "" };
    const poser = async (nom, lu) => { lire("identifier")([{ name: nom, size: 3, lu }]); await fini(); return $("#rows-id").children.at(-1); };
    const el = await poser("a.jpg", photo), bloc = el.querySelector(".infos"), cases = bloc.querySelectorAll("input"), bouton = bloc.querySelector("button");
    const cocher = (...oui) => { cases.forEach((c, i) => { c.checked = oui.includes(i); }); bloc.oninput(); return [bouton.textContent, bouton.disabled]; };
    const creer = async () => { bloc.onsubmit({ preventDefault() {} }); await fini(); return demandes.at(-1); };
    const sortie = { verdict: el.querySelector(".verdict b").textContent, detail: el.querySelector(".verdict span").textContent, titre: bloc.querySelector("legend").textContent,
      note: bloc.querySelector("p").textContent, depart: [bouton.textContent, cases.map((c) => c.checked)], tout: await creer() };
    sortie.deux = [cocher(0, 1), await creer()]; sortie.rien = cocher(); sortie.une = cocher(2);
    el.querySelector(".rm").onclick(); sortie.retire = [oublies.includes("f1"), $("#rows-id").children.length, $("#clear-id").disabled];
    demandes.length = 0; sortie.csv = (await poser("t.csv", { ext: "csv", declared: "txt", family: "data", targets: [], mismatch: true })).querySelector(".verdict b").textContent;
    sortie.inconnu = (await poser("x", { ext: null, targets: [] })).querySelector(".verdict b").textContent; sortie.sansEnvoi = demandes.length;
    serveur["/api/infos/ajouter"] = { id: null, infos: [], remarque: "" }; sortie.vide = (await poser("b.jpg", photo)).querySelector(".verdict span").textContent;
    serveur["/api/infos/ajouter"] = { id: "f2", infos, remarque: "Ce PDF est signé." }; sortie.signe = (await poser("c.jpg", photo)).querySelector(".infos").querySelector("p").textContent;
    let lent; serveur["/api/infos/ajouter"] = () => new Promise((r) => { lent = r; }); const parti = await poser("d.jpg", photo);
    parti.querySelector(".rm").onclick(); lent({ id: "vieux", infos, remarque: "" }); await fini(); sortie.vieux = oublies.includes("vieux");
    $("#clear-id").onclick(); sortie.vider = [$("#rows-id").children.length, oublies.includes("f2")];
    rendre(sortie);""")
    assert r["verdict"] == "C'est bien un JPG." and r["detail"] == "Peut devenir : PNG" and r["titre"] == "3 infos cachées"
    assert r["depart"] == ["Tout retirer", [True, True, True]] and "d'origine ne change pas" in r["note"]
    assert r["tout"] == ["/api/infos/retirer", {"id": "f1", "garder": []}]
    assert r["deux"] == [["Retirer 2 infos", False], ["/api/infos/retirer", {"id": "f1", "garder": ["date"]}]]
    assert r["rien"] == ["Rien à retirer", True] and r["une"] == ["Retirer 1 info", False]
    assert r["retire"] == [True, 0, True] and r["csv"] == "C'est un CSV, nommé .txt." and "non reconnu" in r["inconnu"] and r["sansEnvoi"] == 0
    assert r["vide"] == "Peut devenir : PNG. Aucune info cachée trouvée." and r["signe"] == "Ce PDF est signé."
    assert r["vieux"] and r["vider"] == [0, True]


def test_page_pdf_depot_mot_de_passe_et_retrait():
    r = _node(r"""
    charger("commun/creation.js", "pages/pdf.js");
    let recus = 0;
    serveur["/api/pdf/ajouter"] = ({ file, mot_de_passe }) => (file === "secret.pdf" && mot_de_passe !== "abc" ? { error: mot_de_passe ? "Mot de passe incorrect." : "Ce PDF est protégé.", protege: true }
      : file === "casse.pdf" ? { error: "Ce PDF est abîmé." } : { id: `f${++recus}`, pages: file === "a.pdf" ? [[1, 1], [1, 1]] : [[1, 1]], signe: file === "c.pdf" });
    const ordre = () => lire("pagesPdf.map((p) => p.source.nom + p.rang)"), ligne = (i) => $("#sources-pdf").children[i], note = (i) => ligne(i).children[1];
    lire("ajouterPdf")(["a.pdf", "secret.pdf", "c.pdf", "casse.pdf"].map((name) => ({ name }))); await fini();
    const sortie = { ordre: ordre(), nom: $("#nom-pdf").value, notes: [0, 1, 2, 3].map((i) => note(i).textContent) };
    const essayer = async (mdp) => { const f = note(1).children[0]; f.children[0].value = mdp; f.onsubmit({ preventDefault() {} }); await fini(); return note(1).textContent; };
    sortie.faux = await essayer("non"); sortie.bon = await essayer("abc"); sortie.apres = ordre();
    $("#nom-pdf").value = "tout"; $("#resultat-pdf").value = "1"; $("#proteger-pdf").checked = true; $("#secret-pdf").value = "xyz"; envoyer("#creer-pdf"); await fini(); sortie.demande = demandes.at(-1);
    ligne(0).children[2].onclick(); sortie.retire = [ordre(), oublies.includes("f1"), suivi("#creation-pdf").visible];
    ecoute.pagehide({ persisted: false }); sortie.ferme = ["f2", "f3"].every((id) => oublies.includes(id));
    rendre(sortie);""")
    assert r["ordre"] == ["a.pdf0", "a.pdf1", "c.pdf0"] and r["nom"] == "a"
    assert r["notes"][0] == "2 pages" and "protégé" in r["notes"][1] and "signature" in r["notes"][2] and r["notes"][3] == "Ce PDF est abîmé."
    assert "incorrect" in r["faux"] and r["bon"] == "1 page" and r["apres"] == ["a.pdf0", "a.pdf1", "c.pdf0", "secret.pdf0"]
    pages = [{"id": i, "page": p, "tour": 0, "signature": None} for i, p in (("f1", 0), ("f1", 1), ("f2", 0), ("f3", 0))]
    assert r["demande"] == ["/api/pdf/creer", {"pages": pages, "nom": "tout", "separes": True, "mot_de_passe": "xyz"}]
    assert r["retire"] == [["c.pdf0", "secret.pdf0"], True, False] and r["ferme"]


def test_page_pdf_signer():
    r = _node(r"""
    const encre = [], toile = { clearRect() { encre.length = 0; }, drawImage() {}, translate() {}, rotate() {}, scale() {}, beginPath() {}, moveTo() {}, stroke() {},
      lineTo: (x, y) => encre.push([x, y]), getImageData: (x, y, L, H) => { const data = new Uint8Array(L * H * 4); for (const [a, b] of encre) data[(b * L + a) * 4 + 3] = 255; return { data }; } };
    Object.assign(El.prototype, { getContext: () => toile, setPointerCapture() {}, toDataURL: (t) => `data:${t}`, getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 50 }) });
    const Img = ctx.Image; ctx.Image = class extends Img { decode() { return Promise.resolve(); } naturalWidth = 200; naturalHeight = 100; };
    Object.assign($("#page-signature"), { naturalWidth: 600, naturalHeight: 800, decode: async () => {} });
    Object.assign($("#dessin-signature"), { width: 100, height: 50 });
    const envois = [], avant = ctx.fetch; ctx.fetch = async (url, o) => { envois.push([o?.method || "GET", url]); return url === "/api/signature" ? { ok: true, json: async () => ({ image: null }) } : avant(url, o); };
    serveur["/api/signature"] = { image: null };
    charger("commun/creation.js", "pages/pdf.js", "pages/signature.js");
    serveur["/api/pdf/ajouter"] = { id: "f1", pages: [[1, 1], [1, 1]], signe: false }; lire("ajouterPdf")([{ name: "bail.pdf" }]); await fini();
    const p = (i) => lire(`pagesPdf[${i}]`), place = () => lire("placeSignature"), sortie = {};
    $("#signer-pdf").onclick(); await fini();
    sortie.ouvert = [$("#nom-signature").textContent, $("#page-signature").src, $("#pages-pdf").hidden, $("#poser-signature").disabled, $("#retirer-signature").hidden];
    const d = $("#dessin-signature"), geste = (x, y) => ({ clientX: x, clientY: y, button: 0 });
    d.onpointerdown(geste(10, 10)); d.onpointermove(geste(50, 30)); d.onpointerup();   // 41 × 21 pixels d'encre
    sortie.dessinee = [lire("signature.ratio"), $("#poser-signature").disabled];
    const s = $("#pose-signature"); s.onpointerdown(geste(0, 0)); s.onpointermove(geste(-20, -10)); s.onpointerup(); sortie.glissee = place();
    s.onpointerdown(geste(0, 0)); s.onpointermove(geste(500, 500)); s.onpointerup(); sortie.bord = [place().x + place().l, place().y + lire("hauteurSignature()")];
    $("#taille-signature").oninput({ target: { value: "20" } }); sortie.taille = place().l; s.onkeydown({ key: "ArrowLeft", preventDefault() {} });
    $("#garder-signature").checked = true; await $("#poser-signature").onclick(); await fini();
    sortie.posee = [p(0).signature, Object.keys(p(1).signature), p(1).el.querySelector("img").src, p(1).el.attrs["aria-label"], $("#signature-pdf").hidden, demandes.at(-1)[0]];
    envoyer("#creer-pdf"); await fini(); sortie.demande = demandes.at(-1)[1].pages.map((q) => q.signature && Object.keys(q.signature).sort().join());
    $("#annuler-pdf").onclick(); sortie.annule = [p(1).signature, p(1).el.querySelector("img").src];
    p(0).el.onclick({}); $("#tourner-pdf").onclick(); $("#signer-pdf").onclick(); await fini(); sortie.choisie = [$("#nom-signature").textContent, $("#page-signature").src];
    serveur["/api/signature/photo"] = { error: "Aucune signature trouvée." }; await $("#picker-signature").onchange({ target: { files: [{ name: "a.jpg" }] } }); sortie.rate = $("#etat-signature").textContent;
    serveur["/api/signature/photo"] = { image: "data:photo" }; await $("#picker-signature").onchange({ target: { files: [{ name: "a.jpg" }] } }); sortie.photo = [lire("signature"), $("#etat-signature").textContent];
    await $("#poser-signature").onclick(); await fini(); $("#signer-pdf").onclick(); await fini(); sortie.deja = $("#retirer-signature").hidden;
    $("#retirer-signature").onclick(); sortie.retiree = p(0).signature;
    $("#garder-signature").checked = false; $("#garder-signature").onchange(); await fini(); sortie.efface = envois.at(-1);
    $("#signer-pdf").onclick(); await fini(); $("#sources-pdf").children[0].children[2].onclick(); sortie.fichierRetire = [$("#signature-pdf").hidden, lire("pageSignee")];
    rendre(sortie);""")
    assert r["ouvert"] == ["bail.pdf, page 2", "/api/pdf/vignette/f1/1?grand=1&tour=0", True, True, True]
    assert r["dessinee"] == [pytest.approx(41 / 21), False]
    assert r["glissee"] == {"x": pytest.approx(.35), "y": pytest.approx(.55), "l": .36} and r["bord"] == [pytest.approx(1), pytest.approx(1)] and r["taille"] == .2
    sans, cles, vignette, dit, ferme, garde = r["posee"]
    assert sans is None and set(cles) == {"image", "x", "y", "l", "h", "tour", "vue"} and vignette == "data:image/webp" and dit.endswith("signée") and ferme and garde == "/api/signature"
    assert r["demande"] == [None, "h,image,l,tour,x,y"] and r["annule"] == [None, "/api/pdf/vignette/f1/1"]
    assert r["choisie"] == ["bail.pdf, page 1", "/api/pdf/vignette/f1/0?grand=1&tour=90"]
    assert r["rate"] == "Aucune signature trouvée." and r["photo"] == [{"image": "data:photo", "ratio": 2}, ""] and r["deja"] is False and r["retiree"] is None
    assert r["efface"] == ["DELETE", "/api/signature"] and r["fichierRetire"] == [True, None]


COUPER = r"""
    const choix = $("#creer-coupe"), reglage = (nom, value) => { choix.elements[nom].value = value; choix.oninput(); };
    choix.elements = Object.fromEntries(Object.entries({ facon: "precis", cadrage: "origine", son: "garder", tour: "0", place: "50" }).map(([nom, value]) => [nom, { value }]));
    charger("commun/creation.js", "pages/couper.js");
    serveur["/api/couper/ajouter"] = { id: "f1", duree: 60, definition: [640, 360] };
    const ouvrir = async (...noms) => { lire("ajouterCoupe")(noms.map((name) => ({ name }))); await fini(); }, lecteur = () => lire("coupe.lecteur");
    const noms = () => lire("clipsCoupe.map((c) => c.nom)"), lignes = () => $("#liste-coupe").children, etat = $("#etat-coupe");
"""


def test_page_couper_ouvrir_lire_et_couper():
    r = _node(COUPER + r"""
    await ouvrir("film.mp4");
    const sortie = { infos: $("#infos-coupe").textContent, sorte: lecteur().tag, facon: $("#facon-coupe").hidden };
    $("#temps-debut").onchange({ target: { value: "0:10" } }); lecteur().currentTime = 20; $("#ici-fin").onclick(); sortie.garde = $("#longueur-coupe").textContent;
    $("#lire-coupe").onclick(); const l = lecteur(); sortie.lecture = [l.joue, l.currentTime]; l.currentTime = 20.1; l.ontimeupdate(); sortie.arret = l.joue;   // s'arrête à la fin du passage
    envoyer("#creer-coupe"); await fini(); sortie.demande = demandes.at(-1); sortie.fin = suivi("#creation-coupe").lien;
    l.onerror(); await fini(); sortie.illisible = [lire("coupe.lecteur"), $("#ecran-coupe").children[0].children[0].src ?? $("#ecran-coupe img").src, $("#note-coupe").hidden];
    serveur["/api/couper/ajouter"] = { id: "f2", duree: 5, definition: null }; await ouvrir("son.mp3");   // un son se coupe seul : il remplace la vidéo
    sortie.son = [lecteur().tag, $("#reglages-coupe").hidden, $("#son-coupe").hidden, oublies.includes("f1"), noms()];
    envoyer("#creer-coupe"); await fini(); sortie.demandeSon = demandes.at(-1);
    serveur["/api/couper/ajouter"] = { error: "Déposez une vidéo ou un son." }; await ouvrir("a.pdf"); sortie.refus = [etat.textContent, etat.classList.contains("error"), noms()];
    serveur["/api/couper/ajouter"] = { id: "f3", duree: 5, definition: [1, 1] }; await ouvrir("b.mp4"); sortie.remplace = [noms(), oublies.includes("f2")];
    ecoute.pagehide({ persisted: false }); sortie.ferme = oublies.at(-1);
    rendre(sortie);""")
    assert r["infos"] == "640 × 360, 1:00,0" and r["sorte"] == "video" and not r["facon"]
    assert r["garde"] == "Gardé : 0:10,0" and r["lecture"] == [True, 10] and r["arret"] is False
    assert r["demande"] == ["/api/couper/lancer", {"id": "f1", "debut": 10, "fin": 20, "precis": True}] and r["fin"] == "/api/download/j1"
    assert r["illisible"] == [None, "/api/couper/image/f1/10.0", False]
    assert r["son"] == ["audio", True, False, True, ["son.mp3"]] and r["demandeSon"][0] == "/api/couper/lancer"
    assert r["refus"] == ["a.pdf : Déposez une vidéo ou un son.", True, ["son.mp3"]] and r["remplace"] == [["b.mp4"], True] and r["ferme"] == "f3"


def test_page_couper_assembler():
    r = _node(COUPER + r"""
    let n = 0; serveur["/api/couper/ajouter"] = ({ file }) => ({ id: `f${++n}`, duree: 10, definition: file.endsWith("mp3") ? null : [640, 360] });
    await ouvrir("a.mp4", "b.mp4", "c.mp4");
    const bouton = $("#lancer-coupe"), sortie = { depart: [noms(), $("#compte-coupe").textContent, bouton.textContent, lire("coupe.nom"), $("#facon-coupe").hidden] };
    lignes()[1].children[2].onclick(); reglage("tour", "90"); $("#temps-fin").onchange({ target: { value: "4" } });
    sortie.par_clip = [lire("clipsCoupe.map((c) => c.tour)"), lignes()[1].children[3].textContent, lecteur().controls];
    reglage("cadrage", "vertical"); sortie.dejaVertical = $("#champ-place").hidden;   // 640 × 360 tournée : déjà en 9:16
    lignes()[0].children[2].onclick(); reglage("place", "100");
    const f = $("#ecran-coupe .fenetre").style; sortie.fenetre = [$("#champ-place").hidden, f.width, f.left].map((v) => (typeof v === "string" ? Math.round(parseFloat(v)) : v));
    lignes()[2].children[0].onkeydown({ key: "ArrowUp", preventDefault() {} }); lignes()[0].ondragstart({ dataTransfer: { setData() {} } }); lignes()[1].ondragover();
    sortie.ordre = noms(); lignes()[0].ondragend();
    reglage("son", "normal"); envoyer("#creer-coupe"); await fini(); sortie.demande = demandes.at(-1); sortie.fin = suivi("#creation-coupe").lien;
    await ouvrir("s.mp3"); sortie.son = [etat.textContent, noms().length, oublies];
    lignes()[1].children[4].onclick(); lignes()[1].children[4].onclick(); sortie.reste = [noms(), lire("coupe.nom"), bouton.textContent, suivi("#creation-coupe").visible];
    reglage("cadrage", "origine"); reglage("son", "garder"); sortie.simple = [bouton.textContent, $("#facon-coupe").hidden];
    lignes()[0].children[4].onclick(); sortie.vide = [$("#travail-couper").hidden, lire("coupe")];
    rendre(sortie);""")
    assert r["depart"] == [["a.mp4", "b.mp4", "c.mp4"], "3 vidéos, 0:30,0 en tout", "Assembler les 3 vidéos", "a.mp4", True]
    assert r["par_clip"] == [[0, 90, 0], "0:00,0 à 0:04,0", False] and r["dejaVertical"] and r["fenetre"] == [False, 32, 68]
    assert r["ordre"] == ["c.mp4", "a.mp4", "b.mp4"]
    attendu = [("f3", 10, 0, .5), ("f1", 10, 0, 1), ("f2", 4, 90, .5)]
    assert r["demande"] == ["/api/couper/assembler", {"clips": [{"id": i, "debut": 0, "fin": f, "tour": t, "place": p} for i, f, t, p in attendu], "cadrage": "vertical", "son": "normal"}] and r["fin"]
    assert "se coupe seul" in r["son"][0] and r["son"][1] == 3 and "f4" in r["son"][2]
    assert r["reste"] == [["c.mp4"], "c.mp4", "Créer la vidéo", False] and r["simple"] == ["Couper", False] and r["vide"] == [True, None]


@pytest.mark.parametrize("onglet, recoit", [("#pdf", "pdf 2"), ("#texte", "texte a"), ("#retoucher", "retoucher a"), ("#couper", "couper 2"), ("#sous-titres", "st a"),
                                             ("#identifier", "identifier 2"), ("", "convertir 2")])
def test_fichier_glisse_va_a_la_page_ouverte(onglet, recoit):
    r = _node(r"""
    const vus = [], liste = (nom) => (f) => vus.push(`${nom} ${f.length}`), un = (nom) => (f) => vus.push(`${nom} ${f.name}`);
    Object.assign(ctx, { location: { hash: "%s" }, ajouterPdf: liste("pdf"), ouvrirTexte: un("texte"), ouvrirRetouche: un("retoucher"), ajouterCoupe: liste("couper"), ouvrirSt: un("st"), identifier: liste("identifier"), add: liste("convertir"),
      ajouterUe: liste("unreal"), items: [], zipEnCours: false, list: $("#list"), dessinerCommuns() {}, detourage: { deposer: liste("detourer") }, allegement: { deposer: liste("alleger") } });
    charger("commun/actions.js");
    ecoute.drop({ preventDefault() {}, dataTransfer: { types: ["Files"], files: [{ name: "a" }, { name: "b" }] } });
    rendre(vus);""" % onglet)
    assert r == [recoit]


def test_menu_reduit_et_fenetre_etroite():
    """Un seul bouton : il réduit le menu et s'en souvient, ou l'ouvre sur une fenêtre étroite, où un clic ailleurs et Échap le ferment."""
    r = _node(r"""
      const racine = new El(), garde = {}, evenements = {};
      ctx.document.documentElement = racine;
      ctx.document.addEventListener = (nom, f) => { evenements[nom] = f; };
      ctx.etroite = { matches: false };
      Object.assign(ctx, { matchMedia: () => ctx.etroite, localStorage: { setItem: (c, v) => { garde[c] = v; } }, placerOnglet() {} });
      racine.classList.toggle = function (c) { const oui = !this.contains(c); this[oui ? "add" : "remove"](c); return oui; };
      $(".menu").classList.toggle = racine.classList.toggle;
      charger("commun/menu.js");
      const bouton = $("#plier"), vu = [], noter = () => vu.push([bouton.title, bouton.attrs["aria-expanded"]]);
      noter(); bouton.onclick(); noter();
      vu.push(garde["fily-menu"]);
      ctx.etroite.matches = true; ctx.etroite.onchange(); noter();
      bouton.onclick(); noter(); evenements.keydown({ key: "Escape" }); noter();
      bouton.onclick(); evenements.click({ target: { closest: () => null } }); noter();
      rendre(vu);
    """)
    ferme = ["Ouvrir le menu", False]
    assert r == [["Réduire le menu", True], ["Agrandir le menu", False], "reduit", ferme, ["Fermer le menu", True], ferme, ferme]


def test_favoris_de_la_page_alleger():
    """Appliquer, garder, remplacer sous le même nom et supprimer ; un échec garde la liste à l'écran."""
    r = _node(r"""
      const coches = ["jpg", "png", "mp4"].map((value) => ({ value, checked: value !== "mp4" }));
      const champs = { poids: { value: "2" }, unite: { value: "Mo" }, cote: { value: "", validity: {} }, reduire: { checked: true } }, refaits = [];
      ctx.formulaire = { elements: champs, querySelectorAll: () => coches, oninput: () => refaits.push(champs.poids.value), addEventListener() {} };
      ctx.exigences = () => { if (!(champs.poids.value > 0)) throw new Error("Indiquez un poids supérieur à zéro."); return { cote: champs.cote.value ? +champs.cote.value : null, formats: coches.filter((c) => c.checked).map((c) => c.value), reduire: champs.reduire.checked }; };
      const discord = { nom: "Discord", poids: 10, unite: "Mo", cote: 1920, formats: ["mp4"], reduire: false };
      serveur["/api/parametres"] = (corps) => corps || { favoris: [discord] };
      charger("pages/favoris.js"); await fini();
      const lignes = () => $("#favoris").children.map((b) => [b.children[0].textContent, b.children[0].attrs["aria-pressed"]]);
      const vu = [lignes()];
      $("#favoris").children[0].children[0].onclick();
      vu.push(lignes(), [champs.poids.value, champs.cote.value, champs.reduire.checked, coches.map((c) => c.checked)], refaits);
      const garder = async (nom, poids) => { champs.poids.value = poids; $("#nom-favori").value = nom; envoyer("#nouveau-favori"); await fini(); vu.push([lignes().map((l) => l[0]), $("#erreur-favori").textContent]); };
      await garder("  ", "5"); await garder("Mail", "0"); await garder("Mail", "5"); await garder("MAIL", "7");
      vu.push(demandes.at(-1)[1].favoris[1]);
      const ok = serveur["/api/parametres"]; serveur["/api/parametres"] = { error: "Disque plein" };
      $("#favoris").children[0].children[1].onclick(); await fini(); vu.push([lignes().length, $("#erreur-favori").textContent]);
      serveur["/api/parametres"] = ok;
      $("#favoris").children[0].children[1].onclick(); await fini(); vu.push([lignes().length, $("#erreur-favori").textContent]);
      rendre(vu);
    """)
    assert r[0] == [["Discord", False]] and r[1] == [["Discord", True]]
    assert r[2] == [10, 1920, False, [False, False, True]] and r[3] == [10]   # les fichiers déjà déposés sont refaits
    assert r[4] == [["Discord"], "Donnez un nom à ce favori."] and r[5] == [["Discord"], "Indiquez un poids supérieur à zéro."]
    assert r[6] == [["Discord", "Mail"], ""] and r[7] == [["Discord", "MAIL"], ""]
    assert r[8] == {"nom": "MAIL", "poids": 7, "unite": "Mo", "cote": 1920, "formats": ["mp4"], "reduire": False}
    assert r[9] == [2, "Disque plein"] and r[10] == [1, ""]


RETOUCHER = r"""
  const form = $("#form-retouche"), scene = $("#scene-retouche"), dessins = [];
  Object.assign(form, { reset() {}, elements: { cache: { value: "noir" }, largeur: {}, format: {}, ratio: { value: "" } } });
  $("#image-retouche").getContext = () => ({ translate() {}, rotate: (a) => dessins.push(Math.round(a / Math.PI * 2)), scale: (x) => dessins.push(x), drawImage() {} });
  Object.assign(scene, { getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 50 }), setPointerCapture() {} });
  ctx.Image = class { constructor() { this.naturalWidth = 200; this.naturalHeight = 100; } async decode() {} };
  Object.defineProperty(El.prototype, "lastElementChild", { get() { return this.children.at(-1); } });
  serveur["/api/retoucher/ajouter"] = { id: "f1", largeur: 1000, hauteur: 500, format: "jpg" };
  charger("commun/creation.js", "pages/retoucher.js");
  const ouvrir = async (name) => { $("#picker-retoucher").onchange({ target: { files: [{ name }] } }); await fini(); };
  const etat = (cle) => lire("retouche")[cle], boite = (b) => [b.x, b.y, b.l, b.h];
  const cible = (el, prise, zone) => ({ dataset: prise ? { prise } : {}, closest: (s) => (s === "button" ? null : s === "#cadre-retouche" ? (zone ? null : el) : zone ? el : null) });
  const glisser = (t, de, a) => { scene.onpointerdown({ button: 0, pointerId: 1, target: t, clientX: de[0], clientY: de[1] }); scene.onpointermove({ clientX: a[0], clientY: a[1] }); scene.onpointerup(); };
  const cadre = $("#cadre-retouche"), zone = (i) => $("#zones-retouche").children[i];
"""


def test_retoucher_geometrie():
    r = _node(RETOUCHER + r"""
      const f = Object.fromEntries(["tourner", "retourner", "plusGrand", "etirer"].map((n) => [n, lire(n)])), b = { x: 10, y: 20, l: 30, h: 40 }, B = (o) => boite(o);
      let quatre = b, L = 200, H = 100;
      for (let i = 0; i < 4; i++) { quatre = f.tourner(quatre, L, H); [L, H] = [H, L]; }
      rendre({ droite: B(f.tourner(b, 200, 100)), quatre: B(quatre), miroir: B(f.retourner(b, 200)), carre: B(f.plusGrand(1, 200, 100)), large: B(f.plusGrand(16 / 9, 100, 200)),
        est: B(f.etirer(b, "e", 15, 99, 200, 100)), bute: B(f.etirer(b, "se", 999, 999, 200, 100)), coin: B(f.etirer(b, "no", -99, -5, 200, 100)), mini: B(f.etirer(b, "o", 99, 0, 200, 100)),
        fixe: B(f.etirer({ x: 0, y: 0, l: 20, h: 20 }, "se", 30, 5, 200, 100, 1)), fixeBute: B(f.etirer({ x: 0, y: 0, l: 20, h: 20 }, "se", 900, 5, 200, 100, 1)) });""")
    assert r["droite"] == [40, 10, 40, 30] and r["quatre"] == [10, 20, 30, 40] and r["miroir"] == [160, 20, 30, 40]
    assert r["carre"] == [50, 0, 100, 100] and r["large"] == [0, 72, 100, 56]
    assert r["est"] == [10, 20, 45, 40] and r["bute"] == [10, 20, 190, 80] and r["coin"] == [0, 15, 40, 45] and r["mini"] == [32, 20, 8, 40]
    assert r["fixe"] == [0, 0, 50, 50] and r["fixeBute"] == [0, 0, 100, 100]


def test_page_retoucher_recadrer_cacher_tourner_annuler():
    r = _node(RETOUCHER + r"""
      await ouvrir("carte.png");
      const sortie = { ouvert: [form.hidden, boite(etat("cadre")), form.elements.format.value, $("#annuler-retouche").disabled] };
      glisser(cible(cadre, "se"), [100, 50], [80, 40]); glisser(cible(cadre), [10, 10], [20, 15]);   // un pixel à l'écran : 10 dans l'image
      sortie.cadre = [boite(etat("cadre")), $("#taille-retouche").textContent];
      glisser(cible(cadre), [10, 10], [11, 10]); sortie.clic = lire("passeRetouche").length;
      $("#dessiner-retouche").onclick({ detail: 1 }); glisser(cible(cadre), [60, 30], [40, 20]); $("#dessiner-retouche").onclick({ detail: 1 });
      sortie.zone = etat("zones").map(boite);
      glisser(cible(zone(0), "", true), [50, 25], [45, 25]); sortie.deplacee = etat("zones").map(boite);
      $("#droite-retouche").onclick(); sortie.tourne = [etat("tours"), boite(etat("cadre")), etat("zones").map(boite)];
      $("#miroir-retouche").onclick(); sortie.miroir = [etat("tours"), etat("miroir"), dessins.slice(-2)];
      form.onchange({ target: { name: "largeur", value: "200" } });
      form.elements.cache.value = "flou"; form.onchange({ target: { name: "cache" } }); envoyer("#form-retouche"); await fini();
      sortie.demande = demandes.at(-1); sortie.fin = suivi("#creation-retouche").lien;
      for (let i = 0; i < 3; i++) $("#annuler-retouche").onclick();
      sortie.annule = [etat("tours"), etat("miroir"), etat("largeur"), etat("zones").map(boite), suivi("#creation-retouche").visible];
      scene.onkeydown({ key: "Delete", target: zone(0).querySelector("closest .zone-retouche") && Object.assign(zone(0), { closest: () => zone(0) }), preventDefault() {} }); sortie.supprimee = etat("zones").length;
      form.onchange({ target: { name: "ratio", value: "1" } }); $("#gauche-retouche").onclick(); sortie.carre = boite(etat("cadre"));
      $("#dessiner-retouche").onclick({ detail: 0 }); sortie.clavier = etat("zones").length;
      ecoute.pagehide({ persisted: false }); sortie.ferme = oublies.at(-1);
      rendre(sortie);""")
    assert r["ouvert"] == [False, [0, 0, 1000, 500], "jpg", True]
    assert r["cadre"] == [[100, 50, 800, 400], "carte.png, 1000 × 500 vers 800 × 400"] and r["clic"] == 2
    assert r["zone"] == [[400, 200, 201, 101]] and r["deplacee"] == [[350, 200, 201, 101]]
    assert r["tourne"] == [1, [50, 100, 400, 800], [[199, 350, 101, 201]]]
    assert r["miroir"] == [3, True, [3, -1]]   # retourner une image tournée à droite : retournée d'abord, puis tournée à gauche
    assert r["demande"] == ["/api/retoucher/creer", {"id": "f1", "tours": 3, "miroir": True, "cadre": [50, 100, 400, 800], "zones": [[200, 350, 101, 201]],
                                                    "flou": True, "largeur": 200, "format": "jpg"}] and r["fin"]
    assert r["annule"] == [0, False, None, [[350, 200, 201, 101]], False] and r["supprimee"] == 0
    assert r["carre"] == [0, 250, 500, 500] and r["clavier"] == 1 and r["ferme"] == "f1"


def test_page_retoucher_refus_et_image_remplacee():
    r = _node(RETOUCHER + r"""
      const bon = serveur["/api/retoucher/ajouter"], note = $("#etat-retouche");
      serveur["/api/retoucher/ajouter"] = { error: "Déposez une image." }; await ouvrir("a.csv");
      const refus = [note.textContent, note.classList.contains("error"), form.hidden];
      let lent; serveur["/api/retoucher/ajouter"] = () => new Promise((r) => { lent = r; }); await ouvrir("lente.png");
      serveur["/api/retoucher/ajouter"] = bon; await ouvrir("vite.png"); lent({ id: "vieux" }); await fini();
      rendre({ refus, garde: [lire("imageRetouche.nom"), oublies.includes("vieux"), form.hidden] });""")
    assert r["refus"] == ["Déposez une image.", True, True] and r["garde"] == ["vite.png", True, False]


FILIGRANE = r"""
  const el = (value, type = "text") => ({ value, type }), form = $("#form-filigrane"), envoi = form.querySelector("[type=submit]");
  form.hidden = true;   // comme dans la page
  form.elements = { sorte: el("texte"), texte: el("Copie"), position: el("partout"), opacite: el("30"), taille: el("5") };
  let recus = 0;
  serveur["/api/filigrane/ajouter"] = (c) => c.file.startsWith("non") ? { error: "Déposez une image ou un PDF." } : { id: c.logo ? "logo" + ++recus : c.file, sorte: c.file.endsWith("pdf") ? "pdf" : "image", pages: c.file.endsWith("pdf") ? 3 : 1, signe: c.file.startsWith("signe") };
  let refus = null;
  ctx.fetch = async (url, o) => { demandes.push([url, JSON.parse(o.body)]); return refus ? { ok: false, json: async () => ({ error: refus }) } : { ok: true, blob: async () => ({}) }; };
  charger("commun/creation.js", "pages/filigrane.js");
  const deposer = async (...noms) => { $("#picker-filigrane").onchange({ target: { files: noms.map((name) => ({ name })) } }); await fini(); };
  const logo = async (name) => { $("#picker-logo").onchange({ target: { files: [{ name }] } }); await fini(); };
  const lignes = () => $("#sources-filigrane").children, apercus = () => demandes.filter((d) => d[0].endsWith("apercu")).map((d) => d[1]);
"""


def test_filigrane_apercu_pages_et_copies():
    r = _node(FILIGRANE + r"""
      await deposer("non.csv"); const refuse = [form.hidden, lignes()[0].children[1].textContent];
      await deposer("bail.pdf", "signe.pdf");
      const un = [form.hidden, envoi.textContent, $("#page-filigrane").textContent, $("#page-avant").disabled, lignes().map((l) => l.children[1].textContent)];
      $("#page-apres").onclick(); $("#page-apres").onclick(); await fini();
      const page = [apercus().at(-1).page, apercus().length, $("#page-apres").disabled];
      envoyer("#form-filigrane"); await fini();
      const cree = [demandes.at(-1), suivi("#creation-filigrane").lien !== null];
      form.elements.opacite.value = "50"; form.oninput({ target: { type: "range" } }); await fini();
      const change = [suivi("#creation-filigrane").visible, apercus().at(-1).opacite, $("#dit-opacite").textContent];
      lignes()[1].children[2].onclick(); await fini();
      const retire = [$("#page-filigrane").textContent, apercus().at(-1), oublies.includes("bail.pdf")];
      lignes()[1].children[2].onclick(); await fini();
      rendre({ refuse, un, page, cree, change, retire, vide: form.hidden });
    """)
    assert r["refuse"] == [True, "Déposez une image ou un PDF."]
    assert r["un"] == [False, "Créer les 2 copies", "bail.pdf, page 1 sur 3", True, ["Déposez une image ou un PDF.", "3 pages", "signé : sa signature ne vaudra plus dans la copie"]]
    assert r["page"] == [2, 2, True]   # deux clics rapides : un seul aperçu de plus
    assert r["cree"] == [["/api/filigrane/creer", {"ids": ["bail.pdf", "signe.pdf"], "texte": "Copie", "position": "partout", "opacite": 30, "taille": 5}], True]
    assert r["change"] == [False, 50, "50 %"]   # la copie déjà faite ne correspond plus aux réglages
    assert r["retire"] == ["signe.pdf, page 1 sur 3", {"id": "signe.pdf", "page": 0, "texte": "Copie", "position": "partout", "opacite": 50, "taille": 5}, True]
    assert r["vide"]


def test_filigrane_logo_et_erreurs():
    r = _node(FILIGRANE + r"""
      await deposer("photo.png");
      const erreur = () => $("#erreur-filigrane").textContent, changer = async () => { form.oninput({ target: { type: "radio" } }); await fini(); return erreur(); };
      form.elements.texte.value = "  "; const vide = await changer();
      envoyer("#form-filigrane"); await fini(); const rienCree = !demandes.some((d) => d[0].endsWith("creer"));
      form.elements.sorte.value = "logo"; const sans = await changer();
      await logo("a.png"); await logo("b.png");
      const pose = [erreur(), apercus().at(-1), oublies, $("#nom-logo").textContent, $("#champ-texte").hidden];
      await logo("non.pdf"); const mauvais = [erreur(), $("#nom-logo").textContent];
      refus = "Le logo n'est plus là"; const perdu = await changer();
      ecoute.pagehide({ persisted: false });
      rendre({ vide, rienCree, sans, pose, mauvais, perdu, oublies: [...oublies] });
    """)
    assert r["vide"] == "Écrivez le texte du filigrane." and r["rienCree"] and r["sans"] == "Choisissez un logo."
    assert r["pose"][0] == "" and r["pose"][1] == {"id": "photo.png", "page": 0, "logo": "logo2", "position": "partout", "opacite": 30, "taille": 5}
    assert r["pose"][3:] == ["b.png", True] and r["mauvais"] == ["Déposez une image ou un PDF.", "b.png"]
    assert r["perdu"] == "Le logo n'est plus là" and r["oublies"] == ["logo1", "logo2", "photo.png"]
