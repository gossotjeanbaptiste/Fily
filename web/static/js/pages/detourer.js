// Page Détourer : chaque image déposée part tout de suite au serveur, qui enlève son fond. Celle choisie dans la liste
// s'affiche en grand, avant et après superposés ; la séparation se fait glisser sur l'image elle-même (un curseur
// invisible la couvre, qui marche aussi au clavier).
const detours = [];          // { file, el, state, message, part, jobId, target, essai }
const SORTIES_DETOUR = ["png", "webp", "avif", "tiff", "gif", "ico", "jpg", "bmp", "pdf"];
const FOND_BLANC = ["jpg", "bmp", "pdf"];   // sorties sans transparence
let detourVu = null;         // image affichée en grand
let sortieDetour = "png";    // dernier format choisi : celui des images suivantes
let envois = Promise.resolve();   // une image envoyée après l'autre
const vueDetour = $("#detour"), comparer = vueDetour.querySelector(".comparer");

function detourer(files) {
  for (const file of files) lancerDetour(ligneDetour(file, sortieDetour));
}

function ligneDetour(file, target) {
  const el = $("#row-detour").content.firstElementChild.cloneNode(true);
  const it = { file, el, target };
  el.querySelector(".name").textContent = el.querySelector(".name").title = file.name;   // nom venu du fichier : jamais en HTML
  el.querySelector(".voir").onclick = () => { detourVu = it; dessinerDetours(); };
  el.querySelector(".rm").onclick = () => retirerDetour(it);
  detours.push(it);
  detourVu ||= it;
  $("#rows-detour").append(el);
  return it;
}

// Lance ou relance (autre format, Réessayer). it.essai : un essai remplacé par un plus récent s'arrête de lui-même.
function lancerDetour(it) {
  const essai = it.essai = {}, actif = () => it.essai === essai;
  oublier(it.jobId);
  it.jobId = null;
  etatDetour(it, "attente", "En attente…");
  envois = envois.then(async () => {
    if (!actif()) return;
    try {
      const t = await detect(it.file);
      if (t.error || t.family !== "image") throw new Error(t.error || "Ce n'est pas une image.");
      const fd = new FormData();
      fd.append("file", it.file);
      fd.append("target", it.target);
      fd.append("fond", "1");
      const { id } = await api("/api/convert", { method: "POST", body: fd });
      if (!actif()) return oublier(id);   // retiré ou relancé pendant l'envoi
      suivreDetour(it, id, Date.now());
    } catch (e) { if (actif()) etatDetour(it, "error", e.message); }
  });
}

async function suivreDetour(it, id, debut) {
  it.jobId = id;
  try {
    for (;;) {
      const job = await api(`/api/job/${id}`);
      if (it.jobId !== id) return;
      if (job.status === "done") { prevenir("Fily : image détourée", job.name, debut); return detoure(it, job); }
      if (job.status === "error") throw new Error(job.error);
      // un pourcentage n'arrive que pendant la récupération du modèle, à la toute première image
      if (job.attente) etatDetour(it, "working", placeFile(job.attente));
      else if (job.progress == null) etatDetour(it, "working", "Détourage…");
      else etatDetour(it, "working", "Première fois : récupération du modèle", job.progress);
      await new Promise((r) => setTimeout(r, 300));
    }
  } catch (e) { if (it.jobId === id) etatDetour(it, "error", e.message); }
}

function detoure(it, job) {
  const img = new Image(), thumb = it.el.querySelector(".thumb");
  img.alt = "";
  img.src = `/api/apercu/${it.jobId}/apres`;
  thumb.replaceChildren(img);
  thumb.classList.toggle("blanc", FOND_BLANC.includes(it.target));
  it.nom = job.name;
  etatDetour(it, "done", `Terminé, ${fmtSize(job.size)}`);
}

function retirerDetour(it) {
  it.essai = null;
  oublier(it.jobId);
  it.jobId = null;
  const rang = detours.indexOf(it);
  detours.splice(rang, 1);
  it.el.remove();
  if (detourVu === it) detourVu = detours[rang] || detours[rang - 1] || null;
  dessinerDetours();
}

function etatDetour(it, state, message, part) {
  Object.assign(it, { state, message, part });
  dessinerDetours();
}

function dessinerDetours() {
  $("#detours").hidden = !detours.length;
  $("#count-detour").textContent = detours.length;
  $("#zip-detour").disabled = zipEnCours || !detours.some((i) => i.state === "done");
  for (const i of detours) {
    i.el.className = `row detour-ligne ${i.state || ""}`;
    i.el.querySelector(".label").textContent = i.message + (i.part == null ? "" : ` ${Math.round(i.part * 100)} %`);
    i.el.querySelector(".voir").setAttribute("aria-pressed", i === detourVu);
  }
  const it = detourVu;
  if (!it) return;
  const fini = it.state === "done", occupe = ["attente", "working"].includes(it.state), etat = vueDetour.querySelector(".detour-etat");
  vueDetour.querySelector(".detour-nom").textContent = it.file.name;
  etat.hidden = fini;
  etat.classList.toggle("error", it.state === "error");
  if (etat.firstElementChild.textContent !== it.message) etat.firstElementChild.textContent = it.message;   // relu seulement s'il change
  etat.querySelector(".bar").hidden = !occupe;
  etat.querySelector(".bar").classList.toggle("sans-fin", it.part == null);
  etat.querySelector(".bar b").style.width = it.part == null ? "" : `${it.part * 100}%`;
  const relancable = it.file instanceof Blob;   // faux pour une image retrouvée en rouvrant Fily : le navigateur ne l'a plus
  etat.querySelector("button").hidden = it.state !== "error" || !relancable;
  vueDetour.querySelector(".detour-vue").hidden = !fini;
  const menu = vueDetour.querySelector("select"), lien = vueDetour.querySelector("a");
  menu.value = it.target;
  menu.disabled = occupe || !relancable;
  lien.hidden = !fini;
  if (!fini || comparer.dataset.id === it.jobId) return;   // déjà affichée : la séparation reste où elle est
  comparer.dataset.id = it.jobId;
  comparer.classList.toggle("blanc", FOND_BLANC.includes(it.target));
  for (const vue of ["avant", "apres"]) comparer.querySelector(`.${vue}`).src = `/api/apercu/${it.jobId}/${vue}`;
  lien.href = `/api/download/${it.jobId}`;
  lien.setAttribute("download", it.nom);
  separer(50);
}

function separer(valeur) {
  const curseur = comparer.querySelector("input");
  curseur.value = valeur;
  curseur.setAttribute("aria-valuetext", `${Math.round(valeur)} % avant`);
  comparer.style.setProperty("--part", `${valeur}%`);
}

comparer.querySelector("input").oninput = (e) => separer(e.target.value);
vueDetour.querySelector("select").append(...SORTIES_DETOUR.map((x) => new Option(`${x.toUpperCase()}, fond ${FOND_BLANC.includes(x) ? "blanc" : "transparent"}`, x)));
vueDetour.querySelector("select").onchange = (e) => { sortieDetour = detourVu.target = e.target.value; lancerDetour(detourVu); };
vueDetour.querySelector(".detour-etat button").onclick = () => lancerDetour(detourVu);
$("#picker-detour").onchange = (e) => { detourer([...e.target.files]); e.target.value = ""; };
$("#clear-detour").onclick = () => [...detours].forEach(retirerDetour);
$("#zip-detour").onclick = (e) => zipper(e.currentTarget, detours.filter((i) => i.state === "done").map((i) => i.jobId));
