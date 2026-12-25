// Liste des fichiers : ajout (avec détection du vrai format par le serveur), retrait, état de chaque ligne.

async function add(files) {
  for (const file of files) {
    const it = newRow(file);
    try {
      showDetection(it, await detect(file));
      if (it.family === "video" && it.target) recevoirPistes(it);   // pistes lues sur le fichier entier
    } catch (e) { setState(it, "error", e.message); }
  }
  refresh();
}

// Fichier récupéré par la page « Télécharger une vidéo » : il est déjà sur le PC (tâche job), rien à envoyer.
function addFromLink(job, name, size, site) {
  const it = newRow({ name, size });
  it.job = job.id;
  it.note = site ? `depuis ${site}` : "";
  showDetection(it, job.detected);
  refresh();
}

function newRow(file) {
  const el = tpl.content.firstElementChild.cloneNode(true);
  const it = { file, el, state: "idle", note: "" };
  items.push(it);
  el.querySelector(".name").textContent = file.name;
  el.querySelector(".name").title = file.name;
  el.querySelector(".meta").textContent = fmtSize(file.size);
  el.querySelector(".rm").onclick = () => remove(it);
  el.querySelector(".retry").onclick = () => start(it);
  el.querySelector(".go").onclick = () => start(it);   // ce fichier seul, sans attendre « Tout convertir »
  el.querySelector("select").onchange = (e) => {
    communs[it.family] = "";   // cette ligne sort du format commun
    choisir(it, e.target.value);
    refresh();
  };
  el.querySelector(".fond input").onchange = (e) => enleverFond(it, e.target.checked);
  rows.append(el);
  setState(it, "idle", "Analyse…");
  return it;
}

// Nouvelle sortie d'une ligne ; vide : le fichier est déjà dans le format commun (voir communs.js), rien à convertir.
function choisir(it, cible) {
  const refaire = it.state !== "idle" || !it.target || !cible;
  it.target = it.el.querySelector("select").value = cible;
  it.choix = null;   // autre sortie : ses propres possibilités, on repart de ses choix par défaut
  if (it.notes || it.family === "image") {   // une sortie qui perd la mise en page (PDF en Word, Word en PDF sans LibreOffice) : le dire
    it.resume = it.notes?.[it.target] || (it.fond && ["jpg", "bmp", "pdf"].includes(it.target) ? "fond blanc" : "");
    it.el.querySelector(".meta").textContent = [fmtSize(it.file.size), it.note, it.resume].filter(Boolean).join(", ");
  }
  if (refaire) reset(it);
  if (it.pistes && !it.el.querySelector(".panneau-pistes").hidden) dessinerPistes(it);
}

// Case « Enlever le fond » : la sortie passe en PNG (fond transparent), même pour une image déjà en PNG ; décochée,
// elle revient au format d'avant, sauf si un autre a été choisi entre-temps.
function enleverFond(it, oui) {
  const menu = it.el.querySelector("select");
  communs[it.family] = "";   // cette ligne sort du format commun
  it.fond = oui;
  let cible = it.target;
  if (oui) {
    it.avant = it.target;
    if (!it.cibles.includes("png")) {   // PNG vers PNG : proposé seulement sans le fond
      menu.append(new Option("PNG", "png"));
      it.cibles = [...it.cibles, "png"];
      it.pngAjoute = true;
    }
    cible = "png";
  } else {
    if (cible === "png") cible = it.avant;
    if (it.pngAjoute) {
      menu.querySelector('[value="png"]').remove();
      it.cibles = it.cibles.filter((c) => c !== "png");
      it.pngAjoute = false;
    }
  }
  choisir(it, cible);
  refresh();
}

// Le serveur lit le début et la fin du fichier pour trouver son vrai format, quelle que soit l'extension.
function detect(file) {
  const fd = new FormData();
  fd.append("debut", file.slice(0, ECHANTILLON));
  fd.append("fin", file.slice(Math.max(ECHANTILLON, file.size - ECHANTILLON)));
  fd.append("name", file.name);
  fd.append("taille", file.size);   // un STL binaire ne se reconnaît qu'à sa taille
  return api("/api/detect", { method: "POST", body: fd });
}

function showDetection(it, t) {
  const el = it.el, thumb = el.querySelector(".thumb");
  it.family = t.family;
  it.notes = t.notes;
  el.dataset.family = t.family || "";
  thumb.textContent = (t.ext || t.declared || "?").slice(0, 4).toUpperCase();
  if (t.ext && t.mismatch) {
    it.note = t.declared ? `${t.ext.toUpperCase()} détecté, nommé .${t.declared}` : `${t.ext.toUpperCase()} détecté, sans extension`;
  }
  el.querySelector(".meta").textContent = [fmtSize(it.file.size), it.note].filter(Boolean).join(", ");
  if (t.family === "unreal") {
    t.error = unrealInstalle ? "Asset Unreal : ouvrez la page Unreal."
      : "Asset Unreal : la partie Unreal n'est pas installée (relancez l'installeur de Fily et cochez-la).";
  }
  if (t.error) {
    el.querySelector("select").disabled = true;
    return setState(it, "error", t.error);
  }
  el.querySelector("select").innerHTML = t.targets.map((x) => `<option value="${x}">${x.toUpperCase()}${x === t.ext ? " (extension corrigée)" : ""}</option>`).join("");
  it.cibles = t.targets;
  it.ext = t.ext;
  it.target = t.targets[0];
  el.querySelector(".fond").hidden = t.family !== "image";
  if (t.family === "image" && APERCU.includes(t.ext) && it.file instanceof Blob && it.file.size < 30e6) {
    const img = new Image();
    img.alt = "";
    img.onload = () => { thumb.textContent = ""; thumb.append(img); };
    img.src = URL.createObjectURL(it.file);
  }
  setState(it, "idle", "En attente");
  suivreCommun(it);   // ajouté après le choix d'un format commun : il le suit
}

function remove(it) {
  oublier(it.jobId);
  oublier(it.recu);   // vidéo reçue pour lire ses pistes
  items.splice(items.indexOf(it), 1);
  rendreVignette(it);
  it.el.remove();
  it.el.querySelector("img") && URL.revokeObjectURL(it.el.querySelector("img").src);
  refresh();
}

function reset(it) {
  rendreVignette(it);
  oublier(it.jobId);   // autre format choisi : l'ancien résultat ne sert plus
  it.jobId = null;
  it.el.querySelector(".meta").textContent = [fmtSize(it.file.size), it.note, it.resume].filter(Boolean).join(", ");
  setState(it, "idle", it.target ? "En attente" : `Déjà en ${it.ext.toUpperCase()}, laissé tel quel`);
}

function setState(it, state, label, pct) {
  it.state = state;
  const el = it.el;
  el.className = `row ${state}${state === "working" && pct == null ? " indeterminate" : ""}`;
  const lab = el.querySelector(".label");
  lab.textContent = label;
  if (pct != null) {
    const s = document.createElement("span");
    s.className = "pct";
    s.textContent = ` ${Math.round(pct * 100)} %`;
    lab.append(s);
  }
  el.querySelector(".bar b").style.width = pct != null ? `${pct * 100}%` : "";
  const busy = state === "uploading" || state === "working";
  el.querySelector(".to select").disabled = busy || !it.cibles;
  el.querySelector(".fond input").disabled = busy;
  el.querySelector(".dl").hidden = state !== "done";
  el.querySelector(".retry").hidden = state !== "error" || !it.target;
  el.querySelector(".go").hidden = state !== "idle" || !it.target;
  refresh();
}

