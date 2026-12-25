// Conversion : file d'attente, envoi au serveur local, suivi de 0 à 100 %, résultat.
function start(it) {
  if (it.reception) { it.aLancer = true; return; }   // vidéo encore en lecture des pistes : lancée juste après
  if (!it.target || it.state === "uploading" || it.state === "working") return;
  setState(it, "queued", "Dans la file…");
  pump();
}

function pump() {
  while (running < MAX_PARALLEL) {
    const it = items.find((i) => i.state === "queued");
    if (!it) return;
    running++;
    setState(it, "uploading", "Envoi local…", 0);   // tout de suite : sinon la boucle reprendrait ce même fichier
    run(it).finally(() => { running--; pump(); });
  }
}

function upload(it) {
  return new Promise((resolve, reject) => {
    if (limite && it.file && it.file.size > limite) {   // refusé avant d'envoyer des Go pour rien
      return reject(new Error("Fichier de plus de 8 Go : la limite se désactive dans les Paramètres."));
    }
    const fd = new FormData();
    const deja = it.job || it.recu;   // fichier venu d'un lien, ou vidéo déjà reçue au dépôt : déjà sur le PC
    deja ? fd.append("job", deja) : fd.append("file", it.file);
    if (it.recu && it.choix) fd.append("pistes", JSON.stringify(it.choix));
    if (it.fond) fd.append("fond", "1");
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

// La file ne tient que l'envoi : une fois le fichier sur le serveur, c'est lui qui attend son tour et convertit,
// même si l'onglet est fermé.
async function run(it) {
  const debut = Date.now();
  try {
    const { id } = await upload(it);
    if (!items.includes(it)) return oublier(id);   // retiré pendant l'envoi : ne pas le convertir pour rien
    it.jobId = id;
    suivre(it, id, debut);
  } catch (e) {
    if (items.includes(it)) setState(it, "error", e.message);
  }
}

// Fond à enlever : un pourcentage n'arrive que pendant la récupération du modèle, à la toute première image.
const etape = (job) => !job.fond ? "Conversion…" : job.progress == null ? "Détourage…" : "Première fois : récupération du modèle";

async function suivre(it, id, debut) {
  setState(it, "working", "Conversion…", 0);
  try {
    for (;;) {
      if (!items.includes(it) || it.jobId !== id) return;          // retiré ou format changé entre-temps
      const job = await api(`/api/job/${id}`);
      if (job.status === "done") { prevenir("Fily : conversion terminée", job.name, debut); return done(it, job); }
      if (job.status === "error") { prevenir("Fily : la conversion a échoué", it.file.name, debut); throw new Error(job.error); }
      job.attente ? setState(it, "working", placeFile(job.attente)) : setState(it, "working", etape(job), job.progress);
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
  meta.textContent = `${fmtSize(it.file.size)} → ${fmtSize(job.size)}`;
  if (diff > 0) {
    const g = document.createElement("span");
    g.className = "gain";
    g.textContent = `−${Math.round((diff / it.file.size) * 100)} %`;
    meta.append(" ", g);
  }
  if (job.fond) {
    meta.append(", fond enlevé");
    montrerVignette(it, job.id || it.jobId, ["jpg", "bmp", "pdf"].includes(job.cible));
  }
  stats.n++;
  stats.saved += Math.max(diff, 0);
  chiffre($("#stat-n"), String(stats.n));
  $("#stat-n").nextElementSibling.textContent = stats.n > 1 ? "fichiers convertis" : "fichier converti";
  chiffre($("#stat-saved"), stats.saved ? fmtSize(stats.saved) : "0 o");
  setState(it, "done", "Terminé");
}

