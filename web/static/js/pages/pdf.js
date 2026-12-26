// Page PDF : les pages de tous les fichiers déposés dans une seule grille, à trier, tourner ou retirer. Rien n'est écrit
// avant « Créer le PDF » : la page ne retient que l'ordre et la rotation, le serveur garde les fichiers.
const COULEURS_PDF = ["pdf", "image", "acc", "audio", "document", "data", "video", "modele3d"];
const sourcesPdf = [];        // { id, nom, el, couleur } : un fichier déposé
let pagesPdf = [];            // { source, rang, tour, choisie, signature, el }, dans l'ordre du nouveau PDF ; signature : voir signature.js
const passePdf = [];          // états précédents, pour Annuler
let ancrePdf = null, glissee = null, ajoutsPdf = Promise.resolve();
let pageSignee = null;        // el de la page ouverte pour être signée
const grillePdf = $("#grille-pdf"), nouveauPdf = creation($("#creation-pdf"), "Fily : PDF créé");

// Toute modification passe par ici : elle peut être annulée, et le PDF déjà créé ne lui correspond plus.
function changerPdf(modifier) {
  passePdf.push(pagesPdf.map(({ el, ...p }) => ({ ...p, el })));
  modifier();
  nouveauPdf.vider();
  dessinerPdf();
}

function dessinerPdf() {
  const focus = document.activeElement, choisies = pagesPdf.filter((p) => p.choisie).length;
  $("#travail-pdf").hidden = !pagesPdf.length && !passePdf.length;
  grillePdf.replaceChildren(...pagesPdf.map((p) => p.el));
  if (grillePdf.contains(focus)) focus.focus();   // une page déplacée au clavier garde le focus
  pagesPdf.forEach((p, i) => {
    p.el.setAttribute("aria-pressed", Boolean(p.choisie));
    p.el.setAttribute("aria-label", `${i + 1}. ${p.source.nom}, page ${p.rang + 1}${p.tour ? `, tournée de ${p.tour} degrés` : ""}${p.signature ? ", signée" : ""}`);
    const img = p.el.querySelector("img"), vue = p.signature?.vue || adressePdf(p);
    if (p.el.vue !== vue) img.src = p.el.vue = vue;
    img.style.rotate = `${p.tour}deg`;
  });
  $("#compte-pdf").textContent = `${pagesPdf.length} page${pagesPdf.length > 1 ? "s" : ""}${choisies ? `, ${choisies} choisie${choisies > 1 ? "s" : ""}` : ""}`;
  for (const nom of ["tourner", "garder", "retirer"]) $(`#${nom}-pdf`).disabled = !choisies;
  $("#annuler-pdf").disabled = !passePdf.length;
  $("#creer-pdf button").disabled = $("#signer-pdf").disabled = !pagesPdf.length;
  if (pageSignee && !pagesPdf.some((p) => p.el === pageSignee)) fermerSignature();   // son fichier vient d'être retiré
}

const adressePdf = (p) => `/api/pdf/vignette/${p.source.id}/${p.rang}`;

function choisirPdf(p, plage) {
  const de = pagesPdf.indexOf(ancrePdf), a = pagesPdf.indexOf(p);
  if (plage && de >= 0) pagesPdf.slice(Math.min(de, a), Math.max(de, a) + 1).forEach((q) => { q.choisie = true; });
  else { p.choisie = !p.choisie; ancrePdf = p; }
  dessinerPdf();
}

// Déplace la page (et les autres pages choisies, si elle l'est) devant celle de ce rang.
function deplacerPdf(p, rang) {
  const groupe = p.choisie ? pagesPdf.filter((q) => q.choisie) : [p];
  const avant = pagesPdf.slice(0, rang).filter((q) => !groupe.includes(q)), apres = pagesPdf.slice(rang).filter((q) => !groupe.includes(q));
  const ordre = [...avant, ...groupe, ...apres];
  if (ordre.some((q, i) => q !== pagesPdf[i])) changerPdf(() => { pagesPdf = ordre; });
}

function pagePdf(source, rang) {
  const el = document.createElement("div"), cadre = document.createElement("span"), img = new Image(), nom = document.createElement("span");
  const p = { source, rang, tour: 0, choisie: false, signature: null, el };
  const trouver = () => pagesPdf.find((q) => q.el === el);   // Annuler remplace les pages par leurs copies
  Object.assign(el, { className: "feuillet", tabIndex: 0, draggable: true });
  el.setAttribute("role", "button");
  el.style.setProperty("--fam", `var(--${source.couleur})`);
  Object.assign(img, { loading: "lazy", alt: "", draggable: false, src: adressePdf(p) });
  el.vue = adressePdf(p);
  cadre.append(img);
  nom.textContent = `page ${rang + 1}`;
  el.append(cadre, nom);
  el.onclick = (e) => choisirPdf(trouver(), e.shiftKey);
  el.onkeydown = (e) => {
    const sens = { ArrowLeft: -1, ArrowRight: 1 }[e.key], i = pagesPdf.indexOf(trouver());
    if (e.key === "Enter" || e.key === " ") choisirPdf(trouver(), e.shiftKey);
    else if (sens && e.ctrlKey) deplacerPdf(trouver(), sens < 0 ? Math.max(0, i - 1) : i + 2);
    else if (sens) pagesPdf[i + sens]?.el.focus();
    else return;
    e.preventDefault();
  };
  el.ondragstart = (e) => { glissee = trouver(); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ""); };
  el.ondragend = () => { glissee = null; reperePdf(); };
  return p;
}

// Trait qui montre où la page glissée va se poser ; renvoie ce rang.
function reperePdf(e) {
  grillePdf.querySelectorAll(".avant, .apres").forEach((el) => el.classList.remove("avant", "apres"));
  const el = e?.target.closest(".feuillet");
  if (!el) return pagesPdf.length;
  const cadre = el.getBoundingClientRect(), apres = e.clientX > cadre.left + cadre.width / 2;
  el.classList.add(apres ? "apres" : "avant");
  return pagesPdf.findIndex((p) => p.el === el) + apres;
}
grillePdf.ondragover = (e) => { if (glissee) reperePdf(e); };
grillePdf.ondrop = (e) => { if (glissee) deplacerPdf(glissee, reperePdf(e)); };

// --- fichiers déposés -------------------------------------------------------------------------------------------
function ajouterPdf(files) { for (const file of files) lignePdf(file); }

function lignePdf(file) {
  const source = { nom: file.name, couleur: COULEURS_PDF[sourcesPdf.length % COULEURS_PDF.length], el: document.createElement("li") };
  const nom = document.createElement("b"), note = document.createElement("span"), croix = $("#row-detour").content.querySelector(".rm").cloneNode(true);
  source.el.style.setProperty("--fam", `var(--${source.couleur})`);
  nom.textContent = file.name;   // nom venu du fichier : jamais en HTML
  source.el.append(nom, note, croix);
  croix.onclick = () => retirerSourcePdf(source);
  sourcesPdf.push(source);
  $("#sources-pdf").append(source.el);
  if (sourcesPdf.length === 1) $("#nom-pdf").value = file.name.replace(/\.[^.]+$/, "");
  const envoyer = (secret) => {
    note.textContent = "Lecture…";
    source.el.classList.remove("error");
    ajoutsPdf = ajoutsPdf.then(() => envoyerPdf(source, file, note, secret, envoyer));   // l'un après l'autre : les pages arrivent dans l'ordre
  };
  envoyer();
}

async function envoyerPdf(source, file, note, secret, envoyer) {
  if (!sourcesPdf.includes(source)) return;
  const fd = new FormData();
  fd.append("file", file);
  if (secret) fd.append("mot_de_passe", secret);
  const r = await fetch("/api/pdf/ajouter", { method: "POST", body: fd }).catch(() => null);
  const recu = await r?.json().catch(() => null);
  if (!sourcesPdf.includes(source)) return oublier(recu?.id);   // retiré pendant l'envoi
  if (r?.ok && recu) {
    source.id = recu.id;
    note.textContent = `${recu.pages.length} page${recu.pages.length > 1 ? "s" : ""}${recu.signe ? ", signé : sa signature ne vaudra plus dans le nouveau PDF" : ""}`;
    source.el.classList.toggle("attention", recu.signe);
    pagesPdf.push(...recu.pages.map((_, rang) => pagePdf(source, rang)));
    passePdf.length = 0;   // annuler ne doit pas faire disparaître un fichier qu'on vient d'ajouter
    nouveauPdf.vider();
    return dessinerPdf();
  }
  source.el.classList.add("error");
  note.textContent = recu?.error || "Fily ne répond pas.";
  if (!recu?.protege) return;
  const form = document.createElement("form"), champ = document.createElement("input"), ok = document.createElement("button");
  Object.assign(champ, { type: "password", autocomplete: "off", required: true, placeholder: "Mot de passe" });
  champ.setAttribute("aria-label", `Mot de passe de ${file.name}`);
  Object.assign(ok, { className: "btn secondary", textContent: "Ouvrir" });
  form.onsubmit = (e) => { e.preventDefault(); envoyer(champ.value); };
  form.append(champ, ok);
  note.append(form);
  champ.focus();
}

function retirerSourcePdf(source) {
  oublier(source.id);
  sourcesPdf.splice(sourcesPdf.indexOf(source), 1);
  source.el.remove();
  if (!source.id) return;
  pagesPdf = pagesPdf.filter((p) => p.source !== source);
  passePdf.length = 0;   // ses pages ne peuvent plus revenir
  nouveauPdf.vider();
  dessinerPdf();
}

// --- actions ----------------------------------------------------------------------------------------------------
$("#tourner-pdf").onclick = () => changerPdf(() => pagesPdf.forEach((p) => { if (p.choisie) p.tour = (p.tour + 90) % 360; }));
$("#garder-pdf").onclick = () => changerPdf(() => { pagesPdf = pagesPdf.filter((p) => p.choisie); pagesPdf.forEach((p) => { p.choisie = false; }); });
$("#retirer-pdf").onclick = () => changerPdf(() => { pagesPdf = pagesPdf.filter((p) => !p.choisie); });
$("#annuler-pdf").onclick = () => { pagesPdf = passePdf.pop(); nouveauPdf.vider(); dessinerPdf(); };
$("#picker-pdf").onchange = (e) => { ajouterPdf([...e.target.files]); e.target.value = ""; };
$("#proteger-pdf").onchange = (e) => { $("#champ-secret-pdf").hidden = !e.target.checked; if (e.target.checked) $("#secret-pdf").focus(); };
$("#creer-pdf").oninput = () => nouveauPdf.vider();
$("#creer-pdf").onsubmit = (e) => {
  e.preventDefault();
  const secret = $("#proteger-pdf").checked ? $("#secret-pdf").value : null;
  if (secret === "") return nouveauPdf.erreur("Écrivez le mot de passe, ou décochez la protection.");
  nouveauPdf.lancer("/api/pdf/creer", { pages: pagesPdf.map((p) => ({ id: p.source.id, page: p.rang, tour: p.tour, signature: p.signature && { ...p.signature, vue: undefined } })),
    nom: $("#nom-pdf").value, separes: Boolean($("#resultat-pdf").value), mot_de_passe: secret });
};
// Onglet fermé ou rechargé : la grille ne revient pas, le serveur peut effacer les fichiers déposés.
addEventListener("pagehide", (e) => { if (!e.persisted) sourcesPdf.forEach((s) => oublier(s.id)); });
