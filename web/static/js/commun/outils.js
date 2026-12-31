// Outils communs de l'interface de Fily (chargé en premier).
const $ = (s) => document.querySelector(s);
const rows = $("#rows"), list = $("#list"), tpl = $("#row");
const LABELS = { image: "Images", audio: "Audio", video: "Vidéo", data: "Données", document: "Documents", email: "E-mails", bureautique: "Bureautique", pdf: "PDF", modele3d: "3D", impression: "Impression 3D", soustitres: "Sous-titres", archive: "Archives", unreal: "Unreal" };
const SYNONYMES = ["jpeg", "tif", "heif", "markdown", "yml", "gz"];   // même format qu'une autre extension : pas affichés
const APERCU = ["png", "jpg", "gif", "webp", "bmp", "ico", "avif"];   // images que le navigateur sait afficher
const items = [];          // { file, el, family, target, state, jobId, note }
const stats = { n: 0, saved: 0 };
let limite = 8 * 1024 ** 3;   // taille maximale d'un fichier envoyé (null : désactivée dans les Paramètres)
let unrealInstalle = true;   // faux si la partie Unreal n'a pas été installée (/api/info)
let running = 0;          // conversions en cours
const MAX_PARALLEL = 2;    // envois simultanés vers le serveur (c'est lui qui règle combien de conversions tournent)
let pauseFile = false;    // file du serveur en pause (/api/file) : ce qui tourne finit, rien de nouveau ne démarre
const placeFile = (rang) => `${pauseFile ? "File en pause" : "Dans la file"}, ${rang === 1 ? "1er" : `${rang}e`}`;
const ECHANTILLON = 64 * 1024;   // octets envoyés pour reconnaître le format (début et fin du fichier)

const fmtSize = (b) => b < 1024 ? `${b} o` : b < 1048576 ? `${(b / 1024).toFixed(0)} Ko`
  : b < 1073741824 ? `${(b / 1048576).toFixed(1).replace(".", ",")} Mo` : `${(b / 1073741824).toFixed(2).replace(".", ",")} Go`;

// Fichiers terminés (ids des tâches) réunis dans un .zip. Envoyé par un formulaire dans un cadre caché : le
// navigateur l'enregistre directement sur le disque (avec fetch, plusieurs Go de vidéos resteraient en mémoire).
// Le bouton reste bloqué pendant la préparation (une minute pour 8 Go) : une seconde demande annulerait la première.
let zipEnCours = false;
function zipper(bouton, ids) {
  if (zipEnCours) return;
  zipEnCours = true;
  const libelle = bouton.textContent, jeton = crypto.randomUUID();
  bouton.textContent = "Préparation du .zip…";
  const cadre = $("#cadre-zip") || Object.assign(document.createElement("iframe"), { name: "cadre-zip", id: "cadre-zip", hidden: true });
  const form = Object.assign(document.createElement("form"), { method: "post", action: "/api/zip", target: "cadre-zip", hidden: true });
  form.append(Object.assign(document.createElement("input"), { name: "jeton", value: jeton }));
  for (const id of ids) form.append(Object.assign(document.createElement("input"), { name: "ids", value: id }));
  document.body.append(cadre, form);
  const fini = () => {
    clearInterval(attente);
    cadre.onload = null;
    zipEnCours = false;
    bouton.textContent = libelle;
    refresh(); majLiens(); majUe(); ateliers.forEach((a) => a.dessiner());
  };
  // le navigateur ne signale pas le début d'un enregistrement : le serveur renvoie le jeton en cookie avec le .zip
  const attente = setInterval(() => document.cookie.includes(`fily-zip=${jeton}`) && fini(), 300);
  cadre.onload = () => {   // une page chargée dans le cadre est une erreur : un .zip n'en charge aucune
    if (cadre.contentDocument?.URL === "about:blank") return;   // cadre tout juste créé
    fini();
    alert("Le .zip n'a pas pu être préparé. Vérifiez la place libre sur le disque, puis réessayez.");
  };
  form.submit();
  form.remove();
  refresh(); majLiens(); majUe(); ateliers.forEach((a) => a.dessiner());
}

// Fin d'un travail long (plus de 30 s) pendant que Fily n'est pas sous les yeux : notification de Windows.
// L'onglet en arrière-plan ne vérifie qu'environ une fois par minute : la notification peut arriver avec ce retard.
function prevenir(titre, nom, debut) {
  if ("fenetre" in document.body.dataset) return;   // Fily dans sa fenêtre : le serveur prévient lui-même (_prevenir_fin)
  if (Date.now() - debut < 30000 || !document.hidden && document.hasFocus()) return;
  if (localStorage.getItem("fily-notifier") === "non" || !("Notification" in window) || Notification.permission !== "granted") return;
  const n = new Notification(titre, { body: nom, icon: "/static/img/favicon.ico", tag: nom });
  n.onclick = () => { window.focus(); n.close(); };
}

// Fichier retiré de la liste : le serveur efface sa copie dans le dossier temporaire.
function oublier(id) {
  // keepalive : part même quand l'onglet se ferme (voir reprise.js)
  if (id) fetch(`/api/job/${id}`, { method: "DELETE", keepalive: true }).catch(() => {});
}

async function api(url, opts) {
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || `Erreur ${r.status}`);
  return data;
}
