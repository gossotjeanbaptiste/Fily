// Page Filigrane : l'aperçu est fait par le serveur, avec le même code que la copie : on voit exactement ce qu'on aura.
const COULEUR_FILIGRANE = { image: "var(--image)", pdf: "var(--pdf)" };
const formFiligrane = $("#form-filigrane"), vueFiligrane = $("#vue-filigrane"), erreurFiligrane = $("#erreur-filigrane");
const copiesFiligrane = creation($("#creation-filigrane"), "Fily : copies avec filigrane");
let fichiersFiligrane = [];   // { nom, el, id, pages } ; id absent : en cours d'envoi, ou refusé
let montreFiligrane = null, pageFiligrane = 0, logoFiligrane = null, essaiLogo = null, essaiApercu = null, attenteApercu = null;

function reglagesFiligrane() {
  const { sorte, texte, position, opacite, taille } = formFiligrane.elements, communs = { position: position.value, opacite: Number(opacite.value), taille: Number(taille.value) };
  if (sorte.value === "logo") {
    if (!logoFiligrane) throw new Error("Choisissez un logo.");
    return { ...communs, logo: logoFiligrane };
  }
  if (!texte.value.trim()) throw new Error("Écrivez le texte du filigrane.");
  return { ...communs, texte: texte.value };
}

function dessinerFiligrane() {
  const { sorte, opacite, taille } = formFiligrane.elements, f = montreFiligrane, prets = fichiersFiligrane.filter((x) => x.id);
  formFiligrane.hidden = !f;
  $("#champ-texte").hidden = sorte.value === "logo";
  $("#champ-logo").hidden = sorte.value !== "logo";
  $("#dit-opacite").textContent = `${opacite.value} %`;
  $("#dit-taille").textContent = taille.value;
  fichiersFiligrane.forEach((x) => x.bouton.setAttribute("aria-pressed", x === f));
  if (!f) return;
  $("#page-filigrane").textContent = f.pages > 1 ? `${f.nom}, page ${pageFiligrane + 1} sur ${f.pages}` : f.nom;
  $("#page-avant").hidden = $("#page-apres").hidden = f.pages < 2;
  $("#page-avant").disabled = pageFiligrane === 0;
  $("#page-apres").disabled = pageFiligrane === f.pages - 1;
  formFiligrane.querySelector("[type=submit]").textContent = prets.length > 1 ? `Créer les ${prets.length} copies` : "Créer la copie";
}

function changerFiligrane() {   // un réglage, une page ou un fichier a changé : la copie déjà faite ne correspond plus
  copiesFiligrane.vider();
  montrerFiligrane();
}

function montrerFiligrane() {
  dessinerFiligrane();
  clearTimeout(attenteApercu);
  essaiApercu = null;   // une réponse encore en route ne vaut plus rien
  erreurFiligrane.textContent = "";
  if (!montreFiligrane) return;
  vueFiligrane.classList.add("attend");
  attenteApercu = setTimeout(chargerApercu, 150);   // pendant un glissement : une seule image, la dernière
}

async function chargerApercu() {
  const essai = essaiApercu = {};
  try {
    const corps = JSON.stringify({ id: montreFiligrane.id, page: pageFiligrane, ...reglagesFiligrane() });
    const r = await fetch("/api/filigrane/apercu", { method: "POST", headers: { "Content-Type": "application/json" }, body: corps }).catch(() => null);
    if (!r?.ok) throw new Error((await r?.json().catch(() => null))?.error || "Fily ne répond pas.");
    const image = await r.blob();
    if (essaiApercu !== essai) return;
    URL.revokeObjectURL(vueFiligrane.src);
    vueFiligrane.src = URL.createObjectURL(image);
    vueFiligrane.classList.remove("attend");
  } catch (e) { if (essaiApercu === essai) erreurFiligrane.textContent = e.message; }
}

function voirFiligrane(f, page = 0) { montreFiligrane = f; pageFiligrane = page; montrerFiligrane(); }

// --- fichiers déposés -------------------------------------------------------------------------------------------
async function ajouterFiligrane(files) { for (const file of files) await recevoirFiligrane(file); }   // l'un après l'autre

async function recevoirFiligrane(file) {
  const f = { nom: file.name, el: document.createElement("li"), bouton: document.createElement("button") }, note = document.createElement("span");
  const croix = $("#row-detour").content.querySelector(".rm").cloneNode(true);
  Object.assign(f.bouton, { type: "button", className: "nom", textContent: file.name, disabled: true, onclick: () => voirFiligrane(f) });
  croix.onclick = () => retirerFiligrane(f);
  note.textContent = "Lecture…";
  f.el.append(f.bouton, note, croix);
  fichiersFiligrane.push(f);
  $("#sources-filigrane").append(f.el);
  const fd = new FormData();
  fd.append("file", file);
  try {
    const recu = await api("/api/filigrane/ajouter", { method: "POST", body: fd });
    if (!fichiersFiligrane.includes(f)) return oublier(recu.id);   // retiré pendant l'envoi
    Object.assign(f, { id: recu.id, pages: recu.pages });
    f.bouton.disabled = false;
    f.el.style.setProperty("--fam", COULEUR_FILIGRANE[recu.sorte]);
    f.el.classList.toggle("attention", recu.signe);
    note.textContent = recu.signe ? "signé : sa signature ne vaudra plus dans la copie" : recu.sorte === "pdf" ? `${recu.pages} page${recu.pages > 1 ? "s" : ""}` : "";
    copiesFiligrane.vider();
    if (montreFiligrane) dessinerFiligrane(); else voirFiligrane(f);
  } catch (e) {
    f.el.classList.add("error");
    note.textContent = e.message;
  }
}

function retirerFiligrane(f) {
  oublier(f.id);
  f.el.remove();
  fichiersFiligrane = fichiersFiligrane.filter((x) => x !== f);
  if (!f.id) return;
  copiesFiligrane.vider();
  if (f === montreFiligrane) voirFiligrane(fichiersFiligrane.find((x) => x.id) || null); else dessinerFiligrane();
}

async function choisirLogo(file) {
  if (!file) return;
  const essai = essaiLogo = {}, fd = new FormData();
  fd.append("file", file);
  fd.append("logo", "1");
  try {
    const { id } = await api("/api/filigrane/ajouter", { method: "POST", body: fd });
    if (essaiLogo !== essai) return oublier(id);   // un autre logo a été choisi entre-temps
    oublier(logoFiligrane);
    logoFiligrane = id;
    $("#nom-logo").textContent = file.name;
    changerFiligrane();
  } catch (e) { if (essaiLogo === essai) erreurFiligrane.textContent = e.message; }
}

// --- actions ----------------------------------------------------------------------------------------------------
$("#picker-filigrane").onchange = (e) => { ajouterFiligrane([...e.target.files]); e.target.value = ""; };
$("#picker-logo").onchange = (e) => { choisirLogo(e.target.files[0]); e.target.value = ""; };
$("#page-avant").onclick = () => voirFiligrane(montreFiligrane, pageFiligrane - 1);
$("#page-apres").onclick = () => voirFiligrane(montreFiligrane, pageFiligrane + 1);
formFiligrane.oninput = (e) => { if (e.target.type !== "file") changerFiligrane(); };
formFiligrane.onsubmit = (e) => {
  e.preventDefault();
  try { copiesFiligrane.lancer("/api/filigrane/creer", { ids: fichiersFiligrane.filter((f) => f.id).map((f) => f.id), ...reglagesFiligrane() }); }
  catch (err) { erreurFiligrane.textContent = err.message; }
};
addEventListener("pagehide", (e) => { if (!e.persisted) [logoFiligrane, ...fichiersFiligrane.map((f) => f.id)].forEach(oublier); });
