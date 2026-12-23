// Page Unreal : un .uasset (ou .umap) par ligne avec ses morceaux .uexp/.ubulk/.uptnl, version du jeu et .usmap
// communs à la page, conversion selon le contenu par fily-unreal (texture PNG, modèle GLB, son WAV, le reste JSON).
const assets = [];            // { file, morceaux: Map(ext -> File), el, state, jobId }
const orphelins = new Map();  // nom de base -> [File] : morceaux arrivés avant leur .uasset
const tplUe = $("#row-ue"), rowsUe = $("#rows-ue");
const MORCEAUX = ["uexp", "ubulk", "uptnl"];
const SORTIES_UE = { png: "Texture", glb: "Modèle 3D", wav: "Son", ogg: "Son", json: "Données", zip: "Plusieurs fichiers" };
let usmap = null, enCoursUe = 0;

const extUe = (nom) => (nom.match(/\.([^.]+)$/) || [])[1]?.toLowerCase() || "";
const baseUe = (nom) => nom.replace(/\.[^.]+$/, "").toLowerCase();

function ajouterUe(fichiers) {
  const principaux = fichiers.filter((f) => ["uasset", "umap"].includes(extUe(f.name)));
  for (const f of fichiers.filter((f) => extUe(f.name) === "usmap")) choisirUsmap(f);
  for (const f of principaux) {
    if (assets.some((a) => a.file.name === f.name && a.file.size === f.size)) continue;   // déjà dans la liste
    nouvelAsset(f);
  }
  for (const f of fichiers.filter((f) => MORCEAUX.includes(extUe(f.name)))) {
    const a = assets.find((x) => baseUe(x.file.name) === baseUe(f.name));
    if (a) { a.morceaux.set(extUe(f.name), f); metaUe(a); if (a.state === "error") etatUe(a, "idle", "En attente"); }
    else orphelins.set(baseUe(f.name), [...(orphelins.get(baseUe(f.name)) || []), f]);
  }
  const autres = fichiers.length - principaux.length - fichiers.filter((f) => ["usmap", ...MORCEAUX].includes(extUe(f.name))).length;
  noteUe(autres);
  majUe();
}

function nouvelAsset(file) {
  const el = tplUe.content.firstElementChild.cloneNode(true);
  const a = { file, morceaux: new Map(), el, state: "idle" };
  for (const f of orphelins.get(baseUe(file.name)) || []) a.morceaux.set(extUe(f.name), f);
  orphelins.delete(baseUe(file.name));
  assets.push(a);
  el.querySelector(".name").textContent = el.querySelector(".name").title = file.name;
  el.querySelector(".rm").onclick = () => retirerUe(a);
  el.querySelector(".retry").onclick = () => lancerUe(a);
  rowsUe.append(el);
  metaUe(a);
  etatUe(a, "analyse", "Analyse…");
  detect(file).then((t) => {
    if (!assets.includes(a)) return;
    t.family === "unreal" ? etatUe(a, "idle", "En attente") : etatUe(a, "refuse", "Ce fichier n'est pas un asset Unreal.");
  }).catch((e) => assets.includes(a) && etatUe(a, "refuse", e.message));
}

function metaUe(a) {
  const exts = [...a.morceaux.keys()].map((e) => `.${e}`);
  const poids = [a.file, ...a.morceaux.values()].reduce((s, f) => s + f.size, 0);
  const avec = exts.length ? `avec ${exts.length > 1 ? `${exts.slice(0, -1).join(", ")} et ${exts.at(-1)}` : exts[0]}, ` : "";
  a.el.querySelector(".meta").textContent = avec + fmtSize(poids) + (a.note ? `, ${a.note}` : "");
}

function noteUe(autres) {
  const enAttente = [...orphelins.values()].flat().length;
  const phrases = [];
  if (enAttente) phrases.push(enAttente > 1 ? `${enAttente} morceaux attendent leur .uasset` : "1 morceau attend son .uasset");
  if (autres) phrases.push(autres > 1 ? `${autres} fichiers ignorés : ce ne sont pas des assets Unreal (page Convertir)`
    : "1 fichier ignoré : ce n'est pas un asset Unreal (page Convertir)");
  const n = $("#note-ue");
  n.hidden = !phrases.length;
  n.textContent = phrases.join(". ") + (phrases.length ? "." : "");
}

function etatUe(a, state, label, pct) {
  a.state = state;
  const el = a.el;
  el.className = `row from-ue ${state === "refuse" ? "error" : state}${state === "working" && pct == null ? " indeterminate" : ""}`;
  const lab = el.querySelector(".label");
  lab.textContent = label;
  if (pct != null) lab.append(Object.assign(document.createElement("span"), { className: "pct", textContent: ` ${Math.round(pct * 100)} %` }));
  el.querySelector(".bar b").style.width = pct != null ? `${pct * 100}%` : "";
  el.querySelector(".dl").hidden = state !== "done";
  el.querySelector(".retry").hidden = state !== "error";
  majUe();
}

function majUe() {
  $("#count-ue").textContent = assets.length;
  $("#list-ue").classList.toggle("has-files", assets.length > 0);
  $("#all-ue").disabled = !assets.some((a) => ["idle", "error"].includes(a.state));
  $("#zip-ue").disabled = zipEnCours || !assets.some((a) => a.state === "done");
  $("#clear-ue").disabled = !assets.length || assets.some((a) => ["queued", "working"].includes(a.state));
}

function lancerUe(a) {
  if (!["idle", "error"].includes(a.state)) return;
  etatUe(a, "queued", "Dans la file…");
  pompeUe();
}

function pompeUe() {
  while (enCoursUe < MAX_PARALLEL) {
    const a = assets.find((x) => x.state === "queued");
    if (!a) return;
    enCoursUe++;
    convertirUe(a).finally(() => { enCoursUe--; pompeUe(); });   // libéré une fois l'asset envoyé
  }
}

async function convertirUe(a) {
  const debut = Date.now();
  try {
    const fd = new FormData();
    fd.append("file", a.file);
    fd.append("target", "auto");
    fd.append("jeu", $("#jeu-ue").value);
    for (const f of a.morceaux.values()) fd.append("compagnons", f);
    if (usmap) fd.append("usmap", usmap);
    etatUe(a, "working", "Lecture de l'asset…");
    const { id } = await api("/api/convert", { method: "POST", body: fd });
    a.jobId = id;
    suivreUe(a, id, debut);   // le serveur convertit, même onglet fermé
  } catch (e) {
    if (assets.includes(a)) etatUe(a, "error", e.message);
  }
}

async function suivreUe(a, id, debut) {
  try {
    for (;;) {
      if (!assets.includes(a) || a.jobId !== id) return;
      const job = await api(`/api/job/${id}`);
      if (job.status === "done") { prevenir("Fily : asset exporté", job.name, debut); return recupereUe(a, job); }
      if (job.status === "error") throw new Error(job.error);
      etatUe(a, "working", job.attente ? placeFile(job.attente) : "Lecture de l'asset…");
      await new Promise((r) => setTimeout(r, 300));
    }
  } catch (e) {
    if (assets.includes(a)) etatUe(a, "error", e.message);
  }
}

function recupereUe(a, job) {
  const ext = extUe(job.name);
  const dl = a.el.querySelector(".dl");
  dl.href = `/api/download/${a.jobId}`;
  dl.setAttribute("download", job.name);
  const sortie = a.el.querySelector(".sortie");
  sortie.replaceChildren(Object.assign(document.createElement("span"), { className: "kind", textContent: SORTIES_UE[ext] || "Fichier" }),
    ` ${ext.toUpperCase()}`);
  const thumb = a.el.querySelector(".thumb");
  if (ext === "png") {
    const img = new Image();
    img.alt = "";
    img.onload = () => thumb.replaceChildren(img);
    img.src = dl.href;
  } else {
    thumb.textContent = { glb: "3D", wav: "SON", ogg: "SON", json: "{ }", zip: "ZIP" }[ext] || "UE";
  }
  etatUe(a, "done", "Terminé");
}

function retirerUe(a) {
  oublier(a.jobId);
  assets.splice(assets.indexOf(a), 1);
  a.el.remove();
  majUe();
}

// .usmap et version : communs à toute la page ; les lignes en échec repassent en attente pour un nouvel essai.
function choisirUsmap(f) {
  usmap = f;
  $("#usmap-nom span").textContent = f ? f.name : "Aucun";
  $("#usmap-choisir").textContent = f ? "Changer" : "Joindre";
  $("#usmap-retirer").hidden = !f;
  assets.filter((a) => a.state === "error").forEach((a) => etatUe(a, "idle", "En attente"));
}
$("#usmap-choisir").onclick = () => $("#usmap-ue").click();
$("#usmap-ue").onchange = (e) => { if (e.target.files[0]) choisirUsmap(e.target.files[0]); e.target.value = ""; };
$("#usmap-retirer").onclick = () => choisirUsmap(null);
$("#jeu-ue").onchange = () => assets.filter((a) => a.state === "error").forEach((a) => etatUe(a, "idle", "En attente"));

$("#picker-ue").onchange = (e) => { ajouterUe([...e.target.files]); e.target.value = ""; };
$("#all-ue").onclick = () => assets.filter((a) => ["idle", "error"].includes(a.state)).forEach(lancerUe);
$("#clear-ue").onclick = () => { [...assets].forEach(retirerUe); orphelins.clear(); noteUe(0); };
$("#zip-ue").onclick = (e) => zipper(e.currentTarget, assets.filter((a) => a.state === "done").map((a) => a.jobId));
