// Outils communs de l'interface de Fily (chargé en premier).
const $ = (s) => document.querySelector(s);
const rows = $("#rows"), list = $("#list"), tpl = $("#row");
const LABELS = { image: "Images", audio: "Audio", video: "Vidéo", data: "Données", document: "Documents" };
const SYNONYMES = ["jpeg", "tif", "heif", "markdown"];   // même format qu'une autre extension : pas affichés
const APERCU = ["png", "jpg", "gif", "webp", "bmp", "ico", "avif"];   // images que le navigateur sait afficher
const items = [];          // { file, el, family, target, state, jobId, note }
const stats = { n: 0, saved: 0 };
let limite = 8 * 1024 ** 3;   // taille maximale d'un fichier envoyé (null : désactivée dans les Paramètres)
let unrealInstalle = true;   // faux si la partie Unreal n'a pas été installée (/api/info)
let running = 0;          // conversions en cours
let MAX_PARALLEL = 2;      // ffmpeg occupe déjà tous les cœurs : deux à la fois suffisent (une avec « Ménager le PC »)
const ECHANTILLON = 64 * 1024;   // octets envoyés pour reconnaître le format (début et fin du fichier)

const fmtSize = (b) => b < 1024 ? `${b} o` : b < 1048576 ? `${(b / 1024).toFixed(0)} Ko`
  : b < 1073741824 ? `${(b / 1048576).toFixed(1).replace(".", ",")} Mo` : `${(b / 1073741824).toFixed(2).replace(".", ",")} Go`;

// Fichiers terminés (ids des tâches) réunis dans un .zip, enregistré par le navigateur.
async function zipper(ids) {
  try {
    const r = await fetch("/api/zip", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids }) });
    if (!r.ok) throw new Error((await r.json()).error);
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await r.blob()), download: "fily.zip" });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  } catch (e) { alert(e.message || "Impossible de créer l'archive."); }
}

// Fin d'un travail long (plus de 30 s) pendant que Fily n'est pas sous les yeux : notification de Windows.
// L'onglet en arrière-plan ne vérifie qu'environ une fois par minute : la notification peut arriver avec ce retard.
function prevenir(titre, nom, debut) {
  if (Date.now() - debut < 30000 || !document.hidden && document.hasFocus()) return;
  if (localStorage.getItem("fily-notifier") === "non" || !("Notification" in window) || Notification.permission !== "granted") return;
  const n = new Notification(titre, { body: nom, icon: "/static/favicon.ico", tag: nom });
  n.onclick = () => { window.focus(); n.close(); };
}

// Fichier retiré de la liste : le serveur efface sa copie dans le dossier temporaire.
function oublier(id) {
  if (id) fetch(`/api/job/${id}`, { method: "DELETE" }).catch(() => {});
}

async function api(url, opts) {
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `Erreur ${r.status}`);
  return data;
}
