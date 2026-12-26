// Page Sous-titres : un fichier à la fois. Il est écouté à la demande, les lignes se corrigent ici, et rien n'est créé avant
// « Créer le fichier ». Incrusté, le texte se montre sur une image de la vidéo, faite par le serveur.
const ficheSt = { id: null, nom: "", montree: 0, langue: "", lignes: [], corrige: false };
const creationSt = creation($("#creation-st"), "Fily : sous-titres prêts");
const formSt = $("#creer-st"), vueSt = $("#vue-st img");
let attenteSt = null, essaiVueSt = null;
const ecouteSt = creation($("#ecoute-st"), "Fily : écoute terminée", { verbe: "Écoute", fini: montrerSt });

function noteSt(message, erreur = false) { $("#note-st").textContent = message; $("#options-st").classList.toggle("error", erreur); }

function viderSt() {
  creationSt.vider();
  ecouteSt.vider();
  Object.assign(ficheSt, { lignes: [], corrige: false, montree: 0 });
  essaiVueSt = null;
  $("#lignes-st").textContent = "";
  $("#travail-st").hidden = true;
}

async function ouvrirSt(file) {
  if (ficheSt.corrige && !confirm("Vos corrections seront perdues. Ouvrir quand même un autre fichier ?")) return;
  viderSt();
  oublier(ficheSt.id);
  ficheSt.id = null;
  const essai = ficheSt.essai = {}, fd = new FormData(), lancer = $("#options-st button");
  fd.append("file", file);
  $("#options-st").hidden = false;
  $("#nom-st").textContent = file.name;
  lancer.disabled = true;
  noteSt("Ouverture…");
  try {
    const recu = await api("/api/couper/ajouter", { method: "POST", body: fd });
    if (ficheSt.essai !== essai) return oublier(recu.id);   // un autre fichier est arrivé entre-temps
    Object.assign(ficheSt, { id: recu.id, nom: file.name });
    for (const nom of ["video", "incruste"]) {   // un son n'a pas d'image où les montrer
      const option = $(`#format-st option[value=${nom}]`);
      option.hidden = option.disabled = !recu.definition;
      if (option.disabled && option.selected) formSt.elements.format.value = "srt";
    }
    noteSt(recu.duree ? `Durée : ${tempsSt(recu.duree)}` : "");
    lancer.disabled = false;
  } catch (e) { if (ficheSt.essai === essai) noteSt(e.message, true); }
}

function tempsSt(secondes) {
  const s = Math.floor(secondes), deux = (n) => String(n).padStart(2, "0");
  return `${s >= 3600 ? `${Math.floor(s / 3600)}:` : ""}${deux(Math.floor(s / 60) % 60)}:${deux(s % 60)}`;
}

async function montrerSt(id) {
  const { langue, lignes } = await api(`/api/sous-titres/lus/${id}`);
  modelesSt([$("#options-st [name=modele-st]:checked").value]);
  if (!lignes.length) throw new Error("Aucune parole trouvée dans ce fichier.");
  ficheSt.langue = langue;
  ficheSt.lignes = lignes;
  $("#lignes-st").replaceChildren(...lignes.map((ligne, i) => {
    const li = document.createElement("li"), temps = document.createElement("span"), champ = document.createElement("input");
    temps.textContent = `${tempsSt(ligne.debut)} à ${tempsSt(ligne.fin)}`;
    Object.assign(champ, { type: "text", value: ligne.texte, spellcheck: true, lang: langue, oninput: () => { ligne.texte = champ.value; ficheSt.corrige = true; creationSt.vider(); montrerVueSt(); }, onfocus: () => { ficheSt.montree = i; montrerVueSt(); } });
    champ.setAttribute("aria-label", `Sous-titre ${i + 1}, à ${tempsSt(ligne.debut)}`);
    li.append(temps, champ);
    return li;
  }));
  $("#travail-st").hidden = false;
  dessinerSt();
}

// Modèles déjà sur ce PC : plus rien à télécharger, la note disparaît.
function modelesSt(presents) {
  for (const nom of presents) $(`#options-st [value=${nom}]`).closest("label").querySelector(".a-telecharger").hidden = true;
}

$("#picker-st").onchange = (e) => { if (e.target.files[0]) ouvrirSt(e.target.files[0]); e.target.value = ""; };
$("#options-st").onsubmit = (e) => {
  e.preventDefault();
  if (ficheSt.corrige && !confirm("Vos corrections seront perdues. Écouter à nouveau ?")) return;
  viderSt();
  ecouteSt.lancer("/api/sous-titres/ecouter", { id: ficheSt.id, langue: $("#langue-st").value, modele: $("#options-st [name=modele-st]:checked").value });
};

// --- créer ------------------------------------------------------------------------------------------------------
const NOTES_ST = { video: "Le texte s'affiche si on l'active dans le lecteur. L'image garde sa qualité.", incruste: "Visible partout, même sur les réseaux sociaux, mais impossible à enlever ensuite." };
const incrusteSt = () => formSt.elements.format.value === "incruste";
function styleSt() {
  const { taille, couleur, fond, position } = formSt.elements;
  return { taille: Number(taille.value), couleur: couleur.value, fond: fond.value, position: position.value };
}

function dessinerSt() {
  const format = formSt.elements.format.value;
  $("#style-st").hidden = $("#vue-st").hidden = !incrusteSt();
  formSt.classList.toggle("seul", !incrusteSt());
  $("#dit-format-st").textContent = NOTES_ST[format] || "";
  $("#lancer-st").textContent = NOTES_ST[format] ? "Créer la vidéo" : "Créer le fichier";
  montrerVueSt();
}

function montrerVueSt() {
  clearTimeout(attenteSt);
  if (!incrusteSt() || !ficheSt.lignes.length) return;
  essaiVueSt = null;   // une réponse encore en route ne vaut plus rien
  vueSt.classList.add("attend");
  attenteSt = setTimeout(chargerVueSt, 150);   // pendant un glissement : une seule image, la dernière
}

async function chargerVueSt() {
  const essai = essaiVueSt = {}, ligne = ficheSt.lignes[ficheSt.montree], dit = $("#dit-vue-st");
  try {
    const r = await fetch("/api/sous-titres/apercu", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: ficheSt.id, ligne, style: styleSt() }) }).catch(() => null);
    if (!r?.ok) throw new Error((await r?.json().catch(() => null))?.error || "Fily ne répond pas.");
    const image = await r.blob();
    if (essaiVueSt !== essai) return;
    URL.revokeObjectURL(vueSt.src);
    vueSt.src = URL.createObjectURL(image);
    vueSt.classList.remove("attend");
    dit.textContent = `${ficheSt.nom}, aperçu à ${tempsSt((ligne.debut + ligne.fin) / 2)}. Cliquez dans une ligne pour la voir ici.`;
  } catch (e) { if (essaiVueSt === essai) dit.textContent = e.message; }
}

formSt.oninput = () => { creationSt.vider(); dessinerSt(); };
formSt.onsubmit = (e) => {
  e.preventDefault();
  creationSt.lancer("/api/sous-titres/creer", { id: ficheSt.id, lignes: ficheSt.lignes, langue: ficheSt.langue, format: formSt.elements.format.value, style: incrusteSt() ? styleSt() : null });
};
addEventListener("pagehide", (e) => { if (!e.persisted) { ecouteSt.vider(); creationSt.vider(); oublier(ficheSt.id); } });
