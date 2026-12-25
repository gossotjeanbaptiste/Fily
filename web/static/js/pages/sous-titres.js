// Page Sous-titres : un fichier à la fois. Il est écouté à la demande, les lignes se corrigent ici, et rien n'est créé avant
// « Créer le fichier ».
const ficheSt = { id: null, langue: "", lignes: [], corrige: false };
const creationSt = creation($("#creation-st"), "Fily : sous-titres prêts");
const ecouteSt = creation($("#ecoute-st"), "Fily : écoute terminée", { verbe: "Écoute", fini: montrerSt });

function noteSt(message, erreur = false) { $("#note-st").textContent = message; $("#options-st").classList.toggle("error", erreur); }

function viderSt() {
  creationSt.vider();
  ecouteSt.vider();
  Object.assign(ficheSt, { lignes: [], corrige: false });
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
    ficheSt.id = recu.id;
    const video = $("#format-st option[value=video]");
    video.hidden = video.disabled = !recu.definition;   // un son n'a pas d'image où les montrer
    if (video.disabled && video.selected) $("#format-st").value = "srt";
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
    Object.assign(champ, { type: "text", value: ligne.texte, spellcheck: true, lang: langue, oninput: () => { ligne.texte = champ.value; ficheSt.corrige = true; creationSt.vider(); } });
    champ.setAttribute("aria-label", `Sous-titre ${i + 1}, à ${tempsSt(ligne.debut)}`);
    li.append(temps, champ);
    return li;
  }));
  $("#travail-st").hidden = false;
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
$("#format-st").onchange = () => creationSt.vider();
$("#creer-st").onsubmit = (e) => {
  e.preventDefault();
  creationSt.lancer("/api/sous-titres/creer", { id: ficheSt.id, lignes: ficheSt.lignes, langue: ficheSt.langue, format: $("#format-st").value });
};
addEventListener("pagehide", (e) => { if (!e.persisted) { ecouteSt.vider(); creationSt.vider(); oublier(ficheSt.id); } });
