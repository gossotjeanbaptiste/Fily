// Interface de Fily : file de fichiers, envoi au serveur local, suivi de la conversion (0 à 100 %), téléchargements.
const $ = (s) => document.querySelector(s);
const rows = $("#rows"), list = $("#list"), tpl = $("#row");
const LABELS = { image: "Images", audio: "Audio", video: "Vidéo", data: "Données" };
const items = [];          // { file, el, family, target, state, jobId, size }
let running = 0;
const MAX_PARALLEL = 2;    // ffmpeg occupe déjà tous les cœurs : deux conversions à la fois suffisent
const stats = { n: 0, saved: 0 };

const fmtSize = (b) => b < 1024 ? `${b} o` : b < 1048576 ? `${(b / 1024).toFixed(0)} Ko`
  : b < 1073741824 ? `${(b / 1048576).toFixed(1).replace(".", ",")} Mo` : `${(b / 1073741824).toFixed(2).replace(".", ",")} Go`;
const ext = (name) => (name.includes(".") ? name.split(".").pop().toLowerCase() : "");

async function api(url, opts) {
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `Erreur ${r.status}`);
  return data;
}

// --- en-tête et colonne latérale ---------------------------------------------------------------------------
api("/api/info").then(({ version, formats }) => {
  $("#version").textContent = `v${version}`;
  $("#families").innerHTML = Object.entries(formats).map(([fam, f]) => {
    const extra = fam === "image" ? ["pdf"] : fam === "video" ? ["gif"] : [];
    const chips = f.in.filter((e) => !["jpeg", "tif", "heif"].includes(e)).map((e) => `<span class="chip">${e.toUpperCase()}</span>`)
      .concat(extra.map((e) => `<span class="chip">→ ${e.toUpperCase()}</span>`), fam === "video" ? ['<span class="chip">→ audio</span>'] : []);
    return `<div style="--fam:var(--${fam})"><dt><i></i>${LABELS[fam]}</dt><dd>${chips.join("")}</dd></div>`;
  }).join("");
}).catch(() => {});

// --- ajout de fichiers ---------------------------------------------------------------------------------------
async function add(files) {
  for (const file of files) {
    const el = tpl.content.firstElementChild.cloneNode(true);
    const it = { file, el, state: "idle" };
    items.push(it);
    el.querySelector(".name").textContent = file.name;
    el.querySelector(".name").title = file.name;
    el.querySelector(".meta").textContent = fmtSize(file.size);
    const thumb = el.querySelector(".thumb");
    thumb.textContent = (ext(file.name) || "?").slice(0, 4).toUpperCase();
    el.querySelector(".rm").onclick = () => remove(it);
    el.querySelector(".retry").onclick = () => start(it);
    el.querySelector("select").onchange = (e) => { it.target = e.target.value; if (it.state !== "idle") reset(it); };
    rows.append(el);
    setState(it, "idle", "Analyse…");
    try {
      const t = await api(`/api/targets?name=${encodeURIComponent(file.name)}`);
      it.family = t.family;
      el.dataset.family = t.family || "";
      if (!t.targets.length) { setState(it, "error", "Format non pris en charge par Fily."); el.querySelector("select").disabled = true; continue; }
      el.querySelector("select").innerHTML = t.targets.map((x) => `<option value="${x}">${x.toUpperCase()}</option>`).join("");
      it.target = t.targets[0];
      if (t.family === "image" && file.size < 30e6 && !["heic", "heif", "tif", "tiff"].includes(t.ext)) {
        const img = new Image();
        img.alt = "";
        img.onload = () => { thumb.textContent = ""; thumb.append(img); };
        img.src = URL.createObjectURL(file);
      }
      setState(it, "idle", "En attente");
    } catch (e) { setState(it, "error", e.message); }
  }
  refresh();
}

function remove(it) {
  items.splice(items.indexOf(it), 1);
  it.el.remove();
  it.el.querySelector("img") && URL.revokeObjectURL(it.el.querySelector("img").src);
  refresh();
}

function reset(it) {
  it.jobId = null;
  it.el.querySelector(".meta").textContent = fmtSize(it.file.size);
  setState(it, "idle", "En attente");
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
  el.querySelector("select").disabled = busy || !it.target;
  el.querySelector(".dl").hidden = state !== "done";
  el.querySelector(".retry").hidden = state !== "error" || !it.target;
  refresh();
}

// --- conversion ----------------------------------------------------------------------------------------------
function start(it) {
  if (!it.target || it.state === "uploading" || it.state === "working") return;
  setState(it, "queued", "Dans la file…");
  pump();
}

function pump() {
  while (running < MAX_PARALLEL) {
    const it = items.find((i) => i.state === "queued");
    if (!it) return;
    running++;
    run(it).finally(() => { running--; pump(); });
  }
}

function upload(it) {
  return new Promise((resolve, reject) => {
    const fd = new FormData();
    fd.append("file", it.file);
    fd.append("target", it.target);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/convert");
    xhr.upload.onprogress = (e) => e.lengthComputable && setState(it, "uploading", "Envoi local…", e.loaded / e.total);
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch { /* réponse vide */ }
      xhr.status === 200 ? resolve(data) : reject(new Error(data.error || `Erreur ${xhr.status}`));
    };
    xhr.onerror = () => reject(new Error("Fily ne répond plus : relancez l'application."));
    xhr.send(fd);
  });
}

async function run(it) {
  try {
    const { id } = await upload(it);
    it.jobId = id;
    setState(it, "working", "Conversion…", 0);
    for (;;) {
      if (!items.includes(it) || it.jobId !== id) return;          // retiré ou format changé entre-temps
      const job = await api(`/api/job/${id}`);
      if (job.status === "done") return done(it, job);
      if (job.status === "error") throw new Error(job.error);
      setState(it, "working", "Conversion…", job.progress);
      await new Promise((r) => setTimeout(r, 300));
    }
  } catch (e) {
    if (items.includes(it)) setState(it, "error", e.message);
  }
}

function done(it, job) {
  const a = it.el.querySelector(".dl");
  a.href = `/api/download/${job.id || it.jobId}`;
  a.setAttribute("download", job.name);
  const diff = it.file.size - job.size;
  const meta = it.el.querySelector(".meta");
  meta.textContent = `${fmtSize(it.file.size)} → ${fmtSize(job.size)} `;
  if (diff > 0) {
    const g = document.createElement("span");
    g.className = "gain";
    g.textContent = `−${Math.round((diff / it.file.size) * 100)} %`;
    meta.append(g);
  }
  stats.n++;
  stats.saved += Math.max(diff, 0);
  $("#stat-n").textContent = stats.n;
  $("#stat-n").nextElementSibling.textContent = stats.n > 1 ? "fichiers convertis" : "fichier converti";
  $("#stat-saved").textContent = stats.saved ? fmtSize(stats.saved) : "0 o";
  setState(it, "done", "Terminé");
}

// --- barre d'outils ------------------------------------------------------------------------------------------
function refresh() {
  $("#count").textContent = items.length;
  list.classList.toggle("has-files", items.length > 0);
  $("#all").disabled = !items.some((i) => i.target && ["idle", "error"].includes(i.state));
  $("#zip").disabled = !items.some((i) => i.state === "done");
  $("#clear").disabled = !items.length || items.some((i) => ["uploading", "working"].includes(i.state));
}

$("#all").onclick = () => items.filter((i) => ["idle", "error"].includes(i.state)).forEach(start);
$("#clear").onclick = () => [...items].forEach(remove);
$("#zip").onclick = async () => {
  const ids = items.filter((i) => i.state === "done").map((i) => i.jobId);
  try {
    const r = await fetch("/api/zip", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids }) });
    if (!r.ok) throw new Error((await r.json()).error);
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await r.blob()), download: "fily.zip" });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  } catch (e) { alert(e.message || "Impossible de créer l'archive."); }
};
$("#quit").onclick = async () => {
  if (items.some((i) => ["uploading", "working"].includes(i.state)) && !confirm("Des conversions sont en cours. Fermer Fily quand même ?")) return;
  await fetch("/api/quit", { method: "POST" }).catch(() => {});
  $("#bye").hidden = false;
};

// --- glisser-déposer sur toute la fenêtre ----------------------------------------------------------------------
const drop = $("#drop");
$("#picker").onchange = (e) => { add([...e.target.files]); e.target.value = ""; };
let depth = 0;
addEventListener("dragenter", (e) => { if (e.dataTransfer.types.includes("Files")) { depth++; drop.classList.add("over"); } });
addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; drop.classList.remove("over"); } });
addEventListener("dragover", (e) => e.preventDefault());
addEventListener("drop", (e) => {
  e.preventDefault();
  depth = 0;
  drop.classList.remove("over");
  if (e.dataTransfer.files.length) add([...e.dataTransfer.files]);
});
refresh();
