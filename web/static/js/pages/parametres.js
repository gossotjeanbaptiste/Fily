// Page Paramètres : limite de 8 Go par fichier et « Ménager le PC », enregistrés sur le PC par /api/parametres.
const caseLimite = $("#limite-active"), jauge = $("#jauge"), choixFichiers = $("#fichiers");

function montrerLimite(max) {
  limite = max;
  caseLimite.checked = !!max;
  $("#limite-etat").textContent = max ? "Activée" : "Désactivée";
  $("#note-limite").innerHTML = max
    ? 'Jusqu\'à 8 Go par fichier. Cette limite se désactive dans les <a href="#parametres">Paramètres</a>, avec ses contreparties.'
    : 'Aucune limite de taille par fichier. Voir les contreparties dans les <a href="#parametres">Paramètres</a>.';
}

// Jauge « Ménager le PC » : en cœurs (ce que Windows applique) ou en pourcentage du processeur.
// coeurs : cœurs permis (0 : pleine puissance) ; total : cœurs du PC.
// fichiers : traités à la fois ; fichiers_max : le plus possible avec ce PC et cette jauge.
function montrerMenager({ coeurs, total, fichiers, fichiers_max: max }) {
  if (!total) return;
  jauge.max = total;
  jauge.value = coeurs || total;
  majJauge();
  choixFichiers.replaceChildren(...Array.from({ length: max }, (_, i) => new Option(i + 1, i + 1)));
  choixFichiers.value = fichiers;
  choixFichiers.disabled = max < 2;
  $("#fichiers-note").textContent = total < 4 ? "Ce PC a trop peu de cœurs pour en traiter plusieurs."
    : max < 2 && total < 6 ? "Mettez la jauge au maximum pour pouvoir en traiter deux."
    : max < 2 ? "Montez la jauge pour pouvoir en traiter plusieurs."
    : `Jusqu'à ${max} avec ce PC et cette jauge. Un lot de photos, de sons ou de documents va plus vite ; une vidéo est ralentie par les autres.`;
}

function majJauge() {
  const n = +jauge.value, total = +jauge.max, pc = Math.round((n / total) * 100);
  const enPourcent = localStorage.getItem("fily-unite") === "pourcent";
  $("#jauge-valeur").textContent = enPourcent ? `${pc} % du processeur` : `${n} ${n > 1 ? "cœurs" : "cœur"} sur ${total}`;
  jauge.setAttribute("aria-valuetext", `${n} ${n > 1 ? "cœurs" : "cœur"} sur ${total}, ${pc} %`);
  jauge.style.setProperty("--rempli", `${((n - 1) / Math.max(total - 1, 1)) * 100}%`);
  document.querySelectorAll(".unites button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.unite === (enPourcent ? "pourcent" : "coeurs"))));
  $("#jauge-detail").textContent = n >= total
    ? "Pleine puissance : priorité normale. Le PC peut ralentir pendant une conversion vidéo."
    : `Soit ${enPourcent ? `${n} ${n > 1 ? "cœurs" : "cœur"} sur ${total}` : `${pc} % du processeur`}. En priorité basse.`;
}

// Encodage des vidéos : codec, processeur ou carte graphique, qualité (radios nommés comme les paramètres).
const encodage = $("#encodage"), radioCarte = encodage.querySelector('[name="video_carte"][value="oui"]');
let codecsCarte = null;   // codecs encodés par la carte graphique (null : essai en cours)
let piloteAncien = false;

function montrerVideo(r) {
  for (const [nom, valeur] of [["video_codec", r.video_codec], ["video_carte", r.video_carte ? "oui" : "non"], ["video_qualite", r.video_qualite]]) {
    encodage.querySelector(`[name="${nom}"][value="${valeur}"]`).checked = true;
  }
  majCarte();
}

function majCarte() {
  const noms = { h264: "H.264", h265: "H.265", av1: "AV1" }, codec = encodage.querySelector('[name="video_codec"]:checked')?.value;
  radioCarte.disabled = !codecsCarte?.length;
  radioCarte.closest("label").classList.toggle("off", radioCarte.disabled);
  $("#carte-note").textContent = !codecsCarte ? "Recherche d'une carte compatible…"
    : !codecsCarte.length && piloteAncien ? "Le pilote de votre carte NVIDIA est trop ancien pour Fily. Mettez-le à jour si NVIDIA en propose un plus récent."
    : !codecsCarte.length ? "Aucune carte ou puce NVIDIA, Intel ou AMD compatible trouvée sur ce PC."
    : noms[codec] && !codecsCarte.includes(codec) ? `Votre carte n'encode pas en ${noms[codec]} : le processeur s'en charge.`
    : "NVIDIA, Intel ou AMD, plus rapide et le processeur reste libre. En cas d'échec, et pour le VP9, le processeur prend le relais.";
}

// Enregistre un réglage ; en cas d'échec, l'interrupteur revient où il était.
async function enregistrer(caseACocher, statut, changement, message) {
  caseACocher.disabled = true;
  try {
    const r = await api("/api/parametres", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changement) });
    montrerLimite(r.limite);
    montrerMenager(r);
    montrerVideo(r);
    statut.textContent = message(r);
    statut.className = "enregistre ok";
  } catch (e) {
    if (caseACocher.type === "checkbox") caseACocher.checked = !caseACocher.checked;
    else api("/api/parametres").then((r) => { montrerMenager(r); montrerVideo(r); }).catch(() => {});
    statut.textContent = e.message;
    statut.className = "enregistre erreur";
  } finally {
    caseACocher.disabled = caseACocher === choixFichiers && choixFichiers.length < 2;
  }
}

caseLimite.onchange = () => enregistrer(caseLimite, $("#param-statut"), { sans_limite: !caseLimite.checked },
  (r) => (r.limite ? "Limite de 8 Go réactivée." : "Limite désactivée : les fichiers de toute taille sont acceptés."));
jauge.oninput = majJauge;
jauge.onchange = () => enregistrer(jauge, $("#menager-statut"), { coeurs: +jauge.value },
  (r) => (r.coeurs ? "Enregistré : appliqué dès la prochaine conversion." : "Pleine puissance dès la prochaine conversion."));
choixFichiers.onchange = () => enregistrer(choixFichiers, $("#menager-statut"), { fichiers: +choixFichiers.value },
  () => "Enregistré : appliqué dès le prochain fichier.");
encodage.onchange = ({ target: t }) => enregistrer(t, $("#encodage-statut"),
  { [t.name]: t.name === "video_carte" ? t.value === "oui" : t.value }, () => "Enregistré : appliqué dès la prochaine conversion.");
document.querySelectorAll(".unites button").forEach((b) => {
  b.onclick = () => { localStorage.setItem("fily-unite", b.dataset.unite); majJauge(); };
});

// Notifications : réglage de ce navigateur (la permission est donnée au navigateur, pas à Fily).
const caseNotifier = $("#notifier");
function montrerNotifier() {
  if (!caseNotifier) return;   // Fily dans sa fenêtre : c'est Windows qui prévient, sans réglage
  const actif = "Notification" in window && Notification.permission === "granted" && localStorage.getItem("fily-notifier") !== "non";
  caseNotifier.checked = actif;
  $("#notifier-etat").textContent = actif ? "Activé" : "Désactivé";
}
if (caseNotifier) caseNotifier.onchange = async () => {
  const statut = $("#notifier-statut");
  if (!caseNotifier.checked) {
    localStorage.setItem("fily-notifier", "non");
    statut.textContent = "Plus de notification à la fin des conversions.";
    statut.className = "enregistre ok";
  } else if (!("Notification" in window)) {
    statut.textContent = "Ce navigateur ne sait pas afficher de notification.";
    statut.className = "enregistre erreur";
  } else if (await Notification.requestPermission() === "granted") {
    localStorage.removeItem("fily-notifier");
    statut.textContent = "Activé : Windows préviendra à la fin d'une longue conversion.";
    statut.className = "enregistre ok";
  } else {
    statut.textContent = "Le navigateur bloque les notifications de Fily : autorisez-les dans les paramètres du site (le cadenas à gauche de l'adresse), puis réessayez.";
    statut.className = "enregistre erreur";
  }
  montrerNotifier();
};
montrerNotifier();

// Langue : le serveur traduit pages, scripts et messages ; il suffit de tout recharger.
const choixLangue = $("#langue");
choixLangue.onchange = async () => {
  try {
    await api("/api/parametres", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ langue: choixLangue.value }) });
    location.reload();
  } catch (e) {
    $("#langue-statut").textContent = e.message;
    $("#langue-statut").className = "enregistre erreur";
  }
};

// chargé ici et non par formats.js : la réponse peut arriver avant que ce fichier soit lu
api("/api/parametres").then((r) => { choixLangue.value = r.langue; montrerLimite(r.limite); montrerMenager(r); montrerVideo(r); }).catch(() => {});
api("/api/encodeurs").then((r) => { codecsCarte = r.carte; piloteAncien = r.pilote_ancien; }).catch(() => { codecsCarte = []; }).finally(majCarte);
