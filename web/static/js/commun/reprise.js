// Reprise : en rouvrant Fily, les travaux que le serveur a gardés (finis, en cours ou en attente pendant que
// l'onglet était fermé) reviennent dans leur liste.
function reprendreFichier(t) {
  const it = newRow({ name: t.source, size: t.taille });   // pas de vrai fichier : Réessayer reste caché (pas de cible)
  it.jobId = t.id;
  it.el.querySelector(".thumb").textContent = (t.source.split(".").pop() || "?").slice(0, 4).toUpperCase();
  const choix = it.el.querySelector("select");
  choix.innerHTML = `<option>${(t.cible === "auto" ? t.name.split(".").pop() : t.cible).toUpperCase()}</option>`;
  choix.disabled = true;
  if (t.status === "done") done(it, t);
  else if (t.status === "error") setState(it, "error", t.error);
  else suivre(it, t.id, t.debut * 1000);
}

function reprendreLien(t) {
  const it = nouvelleLigne(t.url, null, t.titre);
  it.info = { title: t.titre };
  it.target = t.cible;
  it.jobId = t.id;
  it.el.querySelectorAll("select").forEach((s) => { s.innerHTML = `<option>${t.cible.toUpperCase()}</option>`; s.disabled = true; });
  if (t.status === "done") recupere(it, t);
  else if (t.status === "error") erreurLien(it, t.error);
  else { etat(it, "working", "Reprise…"); suivreLien(it, t.id, t.debut * 1000); }
}

api("/api/jobs").then((liste) => {
  for (const t of liste) ({ lien: reprendreLien, detourer: (t) => detourage.reprendre(t, { target: t.cible }), alleger: (t) => allegement.reprendre(t) }[t.page] || reprendreFichier)(t);
  if (liste.length) { refresh(); majLiens(); }
}).catch(() => {});

// Perdus si l'onglet se ferme (ou si Fily redémarre, maj.js) : les fichiers pas encore envoyés (le navigateur les tient
// encore) et les textes corrigés à la main.
const texteCorrige = () => ficheTexte.corrige || ficheSt.corrige;
const pasEnvoye = () => items.some((i) => ["queued", "uploading"].includes(i.state)) || assets.some((a) => a.state === "queued") || ateliers.some((a) => a.images.some((i) => i.state === "attente"));
addEventListener("beforeunload", (e) => { if (texteCorrige() || pasEnvoye()) e.preventDefault(); });

// Onglet fermé ou rechargé : les vidéos reçues pour lire leurs pistes ne seront pas reprises (la liste revient sans
// elles), le serveur peut les effacer tout de suite au lieu de les garder jusqu'à la fermeture de Fily.
addEventListener("pagehide", (e) => {
  if (!e.persisted) items.forEach((i) => oublier(i.recu));
});
