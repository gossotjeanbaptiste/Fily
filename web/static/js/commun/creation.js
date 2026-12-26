// Création d'un fichier (pages PDF, Texte, Retoucher, Filigrane, Couper, Sous-titres et Identifier) : la demande part, son avancement s'affiche dans un bloc, puis le lien
// pour le télécharger. Une seule à la fois par page : la suivante remplace la précédente.
// fini(id) : appelé à la place du lien, quand le résultat s'affiche dans la page ; vider() l'oublie.
function creation(bloc, titre, { verbe = "Création", fini } = {}) {
  const suivi = { state: "", jobId: null };
  const texte = document.createElement("p"), barre = document.createElement("span"), part = document.createElement("b");
  const lien = document.createElement("a"), stop = document.createElement("button");
  barre.className = "bar";
  barre.append(part);
  lien.className = "btn primary";
  lien.textContent = "Télécharger";
  Object.assign(stop, { type: "button", className: "btn secondary", textContent: "Arrêter", onclick: () => vider() });
  texte.setAttribute("role", "status");
  bloc.append(texte, barre, lien, stop);

  function etat(state, message, avance) {
    suivi.state = state;
    bloc.hidden = !state;
    bloc.classList.toggle("error", state === "error");
    if (texte.textContent !== message) texte.textContent = message;   // relu seulement s'il change
    barre.hidden = stop.hidden = state !== "working";
    barre.classList.toggle("sans-fin", avance == null);
    part.style.width = avance == null ? "" : `${avance * 100}%`;
    lien.hidden = state !== "done";
  }

  // Oublie le résultat, ou arrête le travail en cours : ce qui est à l'écran ne lui correspond plus.
  function vider() {
    suivi.essai = null;
    oublier(suivi.jobId);
    suivi.jobId = null;
    etat("", "");
  }

  async function lancer(url, demande) {
    vider();
    const essai = suivi.essai = {}, debut = Date.now();
    etat("working", "Préparation…");
    try {
      const { id } = await api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(demande) });
      if (suivi.essai !== essai) return oublier(id);   // arrêté pendant l'envoi
      suivi.jobId = id;
      for (;;) {
        const job = await api(`/api/job/${id}`);
        if (suivi.essai !== essai) return;
        if (job.status === "error") throw new Error(job.error);
        if (job.status === "done" && fini) {
          await fini(id);
          etat("", "");
          return prevenir(titre, job.source, debut);
        }
        if (job.status === "done") {
          lien.href = `/api/download/${id}`;
          lien.setAttribute("download", job.name);
          etat("done", `${job.name} est prêt, ${fmtSize(job.size)}`);
          return prevenir(titre, job.name, debut);
        }
        etat("working", job.attente ? placeFile(job.attente) : `${verbe}… ${job.progress == null ? "" : `${Math.round(job.progress * 100)} %`}`, job.attente ? null : job.progress);
        await new Promise((r) => setTimeout(r, 300));
      }
    } catch (e) { if (suivi.essai === essai) etat("error", e.message); }
  }

  etat("", "");
  ateliers.push({ images: [suivi], dessiner() {} });   // « Quitter » prévient tant qu'un travail tourne
  return { lancer, vider, erreur: (message) => { vider(); etat("error", message); } };
}
