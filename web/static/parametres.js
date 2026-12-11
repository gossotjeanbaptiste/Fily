// Page Paramètres : limite de 8 Go par fichier et « Ménager le PC », enregistrés sur le PC par /api/parametres.
const caseLimite = $("#limite-active"), caseMenager = $("#menager");

function montrerLimite(max) {
  limite = max;
  caseLimite.checked = !!max;
  $("#limite-etat").textContent = max ? "Activée" : "Désactivée";
  $("#note-limite").innerHTML = max
    ? 'Jusqu\'à 8 Go par fichier. Cette limite se désactive dans les <a href="#parametres">Paramètres</a>, avec ses contreparties.'
    : 'Aucune limite de taille par fichier. Voir les contreparties dans les <a href="#parametres">Paramètres</a>.';
}

function montrerMenager(actif, coeurs) {
  caseMenager.checked = actif;
  MAX_PARALLEL = actif ? 1 : 2;
  $("#menager-etat").textContent = actif ? "Activé" : "Désactivé";
  if (coeurs) $("#coeurs-menager").textContent = `${Math.max(1, Math.floor(coeurs / 2))} sur ${coeurs} ici`;
}

// Enregistre un réglage ; en cas d'échec, l'interrupteur revient où il était.
async function enregistrer(caseACocher, statut, changement, message) {
  caseACocher.disabled = true;
  try {
    const r = await api("/api/parametres", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changement) });
    montrerLimite(r.limite);
    montrerMenager(r.menager, r.coeurs);
    statut.textContent = message(r);
    statut.className = "enregistre ok";
  } catch (e) {
    caseACocher.checked = !caseACocher.checked;
    statut.textContent = e.message;
    statut.className = "enregistre erreur";
  } finally {
    caseACocher.disabled = false;
  }
}

caseLimite.onchange = () => enregistrer(caseLimite, $("#param-statut"), { sans_limite: !caseLimite.checked },
  (r) => (r.limite ? "Limite de 8 Go réactivée." : "Limite désactivée : les fichiers de toute taille sont acceptés."));
caseMenager.onchange = () => enregistrer(caseMenager, $("#menager-statut"), { menager: caseMenager.checked },
  (r) => (r.menager ? "Fily ménage le PC dès la prochaine conversion." : "Pleine puissance dès la prochaine conversion."));
api("/api/parametres").then((r) => montrerMenager(r.menager, r.coeurs)).catch(() => {});

// Notifications : réglage de ce navigateur (la permission est donnée au navigateur, pas à Fily).
const caseNotifier = $("#notifier");
function montrerNotifier() {
  const actif = "Notification" in window && Notification.permission === "granted" && localStorage.getItem("fily-notifier") !== "non";
  caseNotifier.checked = actif;
  $("#notifier-etat").textContent = actif ? "Activé" : "Désactivé";
}
caseNotifier.onchange = async () => {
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
