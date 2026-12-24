// Page « Télécharger une vidéo » : liens collés, playlists, choix du format, de la qualité et des fps, suivi.
const rowsLien = $("#rows-lien"), tplLien = $("#row-lien"), tplGroupe = $("#groupe-lien");
const liens = [];          // { url, el, groupe, info, target, height, fps, state, jobId, job }
const statsLien = { n: 0, poids: 0 };
let enCours = 0;           // analyses et téléchargements de liens en cours
const FORMATS_LIEN = ["mp4", "webm", "mkv", "mp3", "m4a", "wav", "flac", "ogg"];
const AUDIO_LIEN = ["mp3", "m4a", "wav", "flac", "ogg"];
const NOTE_LIEN = "Pour vos propres vidéos ou du contenu libre de droits.";
const JSON_POST = (corps) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });

const fmtDuree = (s) => {
  if (!s) return "";
  s = Math.round(s);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${r}` : `${m}:${r}`;
};

function options(select, liste) {   // liste de [valeur, libellé] ; textContent : les titres viennent de sites externes
  select.replaceChildren(...liste.map(([v, l]) => Object.assign(document.createElement("option"), { value: v, textContent: l })));
}

$("#paste").onsubmit = async (e) => {
  e.preventDefault();
  const champ = $("#url"), bouton = $("#paste .btn"), note = $("#paste-note");
  bouton.disabled = true;
  bouton.textContent = "Analyse…";
  note.className = "paste-note";
  note.textContent = "Fily lit le lien…";
  try {
    const { moteur } = await api("/api/info");
    if (!moteur) note.textContent = "Premier lien : Fily récupère d'abord un outil pour YouTube (44 Mo, une seule fois), puis lit le lien…";
    const info = await api("/api/lien/infos", JSON_POST({ url: champ.value.trim() }));
    if (info.playlist) ajouterPlaylist(info);
    else remplir(nouvelleLigne(champ.value.trim()), info);
    note.textContent = info.playlist && info.total > info.entries.length
      ? `Playlist de ${info.total} éléments : les ${info.entries.length} premiers sont ajoutés.` : NOTE_LIEN;
    champ.value = "";
  } catch (err) {
    note.className = "paste-note err";
    note.textContent = err.message;
  } finally {
    bouton.disabled = false;
    bouton.textContent = "Ajouter";
    majLiens();
  }
};

function nouvelleLigne(url, groupe, titre) {
  const el = tplLien.content.firstElementChild.cloneNode(true);
  const it = { url, el, groupe, state: "idle", info: null, titre: titre || url };
  liens.push(it);
  const [fmt, qual, fps] = el.querySelectorAll("select");
  fmt.onchange = () => { it.target = fmt.value; formatsLien(it); };
  qual.onchange = () => { it.height = +qual.value || null; listeFps(it); };
  fps.onchange = () => { it.fps = +fps.value || null; };
  el.querySelector(".rm").onclick = () => retirer(it);
  el.querySelector(".go").onclick = () => lancer(it);
  el.querySelector(".retry").onclick = () => lancer(it);
  el.querySelector(".conv").onclick = () => {
    addFromLink({ ...it.job, id: it.jobId }, it.job.name, it.job.size, it.info.site);
    location.hash = "#convertir";
  };
  rowsLien.append(el);
  metaLien(it);
  etat(it, "idle", "Analyse…");
  return it;
}

function remplir(it, info) {
  it.info = info;
  it.titre = info.title;
  const thumb = it.el.querySelector(".thumb");
  if (info.thumbnail) {
    const img = Object.assign(new Image(), { alt: "", referrerPolicy: "no-referrer" });
    img.onload = () => thumb.replaceChildren(img);
    img.src = info.thumbnail;
  }
  const fmt = it.el.querySelector(".fmt");
  options(fmt, info.targets.map((x) => [x, x.toUpperCase()]));
  if (it.groupe && info.targets.includes(it.groupe.cible)) fmt.value = it.groupe.cible;
  it.target = fmt.value;
  formatsLien(it);
  metaLien(it);
  etat(it, "idle", "Prêt");
}

// Format choisi : un son n'a ni qualité ni fps ; une vidéo propose ses qualités réelles, la meilleure d'abord.
function formatsLien(it) {
  const audio = AUDIO_LIEN.includes(it.target), qualites = it.info.qualities || [];
  it.el.dataset.family = audio ? "audio" : "video";
  it.el.querySelector(".to").classList.toggle("audio", audio);
  if (!it.el.querySelector(".thumb img")) it.el.querySelector(".thumb").textContent = it.target.toUpperCase();
  options(it.el.querySelector(".qual"), audio || !qualites.length ? [["", "Meilleure"]] : qualites.map((q) => [q.height, `${q.height}p`]));
  it.height = audio ? null : qualites[0]?.height || null;
  listeFps(it);
  etat(it, it.state, it.el.querySelector(".label").textContent);
}

function listeFps(it) {
  const fps = AUDIO_LIEN.includes(it.target) ? [] : it.info.qualities.find((q) => q.height === it.height)?.fps || [];
  options(it.el.querySelector(".fps"), fps.length ? fps.map((f) => [f, `${f} fps`]) : [["", "Auto"]]);
  it.fps = fps[0] || null;   // le maximum disponible pour cette qualité
  etat(it, it.state, it.el.querySelector(".label").textContent);
}

function metaLien(it, erreur) {
  const meta = it.el.querySelector(".meta"), parts = [];
  it.el.querySelector(".name").textContent = it.el.querySelector(".name").title = it.titre;
  if (erreur) {
    meta.replaceChildren(Object.assign(document.createElement("span"), { className: "why", textContent: erreur, title: erreur }));
    return;
  }
  if (it.info?.site) {
    const site = Object.assign(document.createElement("span"), { className: "site" });
    site.append(document.createElement("i"), it.info.site);
    parts.push(site);
  }
  const extra = [it.job ? fmtSize(it.job.size) : fmtDuree(it.info?.duration ?? it.duree)].filter(Boolean);
  meta.replaceChildren(...parts, ...(parts.length && extra.length ? [", "] : []), ...extra);
}

function etat(it, state, label, pct) {
  it.state = state;
  const el = it.el;
  el.className = `row from-link${it.groupe ? " in-group" : ""} ${state}${state === "working" && pct == null ? " indeterminate" : ""}`;
  const lab = el.querySelector(".label");
  lab.textContent = label;
  if (pct != null) lab.append(Object.assign(document.createElement("span"), { className: "pct", textContent: ` ${Math.round(pct * 100)} %` }));
  el.querySelector(".bar b").style.width = pct != null ? `${pct * 100}%` : "";
  const occupe = ["queued", "working", "a-analyser"].includes(state);
  el.querySelectorAll("select").forEach((s) => { s.disabled = occupe || state === "done" || !it.info || (s.classList.contains("qual") && s.options.length < 2); });
  el.querySelector(".go").hidden = state !== "idle" || !it.info;
  el.querySelector(".dl").hidden = el.querySelector(".conv").hidden = state !== "done";
  el.querySelector(".retry").hidden = state !== "error";
  majLiens();
}

function erreurLien(it, message) {
  metaLien(it, message);
  etat(it, "error", "Échec");
}

function ajouterPlaylist(info) {
  const el = tplGroupe.content.firstElementChild.cloneNode(true);
  const groupe = { el, cible: "" };
  el.querySelector(".gname").append(Object.assign(document.createElement("b"), { textContent: info.playlist }),
    `, ${info.total} élément${info.total > 1 ? "s" : ""}`);
  const gfmt = el.querySelector(".gfmt");
  options(gfmt, [["", "Format par ligne"], ...FORMATS_LIEN.map((f) => [f, `Tout en ${f.toUpperCase()}`])]);
  gfmt.onchange = () => {
    groupe.cible = gfmt.value;
    liens.filter((i) => i.groupe === groupe && i.info && ["idle", "error"].includes(i.state) && i.info.targets.includes(groupe.cible))
      .forEach((i) => { i.el.querySelector(".fmt").value = i.target = groupe.cible; formatsLien(i); });
  };
  el.querySelector(".grm").onclick = () => liens.filter((i) => i.groupe === groupe).forEach(retirer);
  rowsLien.append(el);
  for (const e of info.entries) {
    const it = nouvelleLigne(e.url, groupe, e.title);
    it.duree = e.duration;
    metaLien(it);
    etat(it, "a-analyser", "En file");
  }
  pompe();
}

// File d'attente commune : les téléchargements demandés d'abord, puis les analyses de playlist (qualités).
// Les téléchargements partent tout de suite : le serveur les fait attendre leur tour (jauge Ménager le PC).
function pompe() {
  liens.filter((i) => i.state === "queued").forEach(telechargerLien);
  while (enCours < MAX_PARALLEL) {
    const it = liens.find((i) => i.state === "a-analyser");
    if (!it) return;
    enCours++;
    analyser(it).finally(() => { enCours--; pompe(); });
  }
}

async function analyser(it) {
  etat(it, "working", "Analyse…");
  try {
    const info = await api("/api/lien/infos", JSON_POST({ url: it.url }));
    if (!liens.includes(it)) return;
    if (info.playlist) throw new Error("Ce lien est lui-même une playlist : collez-le à part.");
    remplir(it, info);
  } catch (e) {
    if (liens.includes(it)) erreurLien(it, e.message);
  }
}

function lancer(it) {
  if (["queued", "working", "a-analyser"].includes(it.state)) return;
  if (!it.info) etat(it, "a-analyser", "En file");
  else { metaLien(it); etat(it, "queued", "Dans la file…"); }
  pompe();
}

async function telechargerLien(it) {
  etat(it, "working", "Connexion au site…");   // tout de suite : pompe() ne le relance pas
  try {
    const { id } = await api("/api/lien/telecharger",
      JSON_POST({ url: it.url, target: it.target, height: it.height, fps: it.fps, title: it.info.title }));
    it.jobId = id;
    await suivreLien(it, id, Date.now());
  } catch (e) {
    if (liens.includes(it)) erreurLien(it, e.message);
  }
}

async function suivreLien(it, id, debut) {
  try {
    let commence = false;
    for (;;) {
      if (!liens.includes(it)) return;
      const job = await api(`/api/job/${id}`);
      if (job.status === "done") { prevenir("Fily : vidéo récupérée", job.name, debut); return recupere(it, job); }
      if (job.status === "error") { prevenir("Fily : le téléchargement a échoué", it.info.title, debut); throw new Error(job.error); }
      commence ||= job.progress != null;
      // pourcentage inconnu : avant le premier octet, ou pendant l'assemblage de l'image et du son
      if (job.attente) etat(it, "working", placeFile(job.attente));
      else etat(it, "working", job.progress != null ? "Récupération…" : commence ? "Assemblage…" : "Connexion au site…", job.progress);
      await new Promise((r) => setTimeout(r, 500));
    }
  } catch (e) {
    if (liens.includes(it)) erreurLien(it, e.message);
  }
}

function recupere(it, job) {
  it.job = job;
  const a = it.el.querySelector(".dl");
  a.href = `/api/download/${it.jobId}`;
  a.setAttribute("download", job.name);
  statsLien.n++;
  statsLien.poids += job.size;
  chiffre($("#stat-liens"), String(statsLien.n));
  $("#stat-liens").nextElementSibling.textContent = statsLien.n > 1 ? "liens récupérés" : "lien récupéré";
  chiffre($("#stat-poids"), fmtSize(statsLien.poids));
  metaLien(it);
  etat(it, "done", "Récupéré");
}

function retirer(it) {
  // gardé tant qu'une ligne de Convertir doit encore le copier (envoyée, pas encore convertie)
  if (!items.some((i) => i.job === it.jobId && !i.jobId)) oublier(it.jobId);
  liens.splice(liens.indexOf(it), 1);
  it.el.remove();
  if (it.groupe && !liens.some((i) => i.groupe === it.groupe)) it.groupe.el.remove();
  majLiens();
}

function majLiens() {
  $("#count-lien").textContent = liens.length;
  $("#list-lien").classList.toggle("has-files", liens.length > 0);
  $("#all-lien").disabled = !liens.some((i) => i.info && ["idle", "error"].includes(i.state));
  $("#zip-lien").disabled = zipEnCours || !liens.some((i) => i.state === "done");
  $("#clear-lien").disabled = !liens.length || liens.some((i) => i.state === "working");
}

$("#all-lien").onclick = () => liens.filter((i) => i.info && ["idle", "error"].includes(i.state)).forEach(lancer);
$("#clear-lien").onclick = () => [...liens].forEach(retirer);
$("#zip-lien").onclick = (e) => zipper(e.currentTarget, liens.filter((i) => i.state === "done").map((i) => i.jobId));
