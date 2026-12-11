// Page Paramètres : limite de 8 Go par fichier, désactivable (enregistrée sur le PC par /api/parametres).
const caseLimite = $("#limite-active");

function montrerLimite(max) {
  limite = max;
  caseLimite.checked = !!max;
  $("#limite-etat").textContent = max ? "Activée" : "Désactivée";
  $("#note-limite").innerHTML = max
    ? 'Jusqu\'à 8 Go par fichier. Cette limite se désactive dans les <a href="#parametres">Paramètres</a>, avec ses contreparties.'
    : 'Aucune limite de taille par fichier. Voir les contreparties dans les <a href="#parametres">Paramètres</a>.';
}

caseLimite.onchange = async () => {
  const statut = $("#param-statut");
  caseLimite.disabled = true;
  try {
    const r = await api("/api/parametres", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sans_limite: !caseLimite.checked }) });
    montrerLimite(r.limite);
    statut.textContent = r.limite ? "Limite de 8 Go réactivée." : "Limite désactivée : les fichiers de toute taille sont acceptés.";
    statut.className = "enregistre ok";
  } catch (e) {
    caseLimite.checked = !caseLimite.checked;   // rien n'a changé
    statut.textContent = e.message;
    statut.className = "enregistre erreur";
  } finally {
    caseLimite.disabled = false;
  }
};
