// Barre d'outils, bouton Quitter et glisser-déposer sur toute la fenêtre (chargé en dernier).
function refresh() {
  $("#count").textContent = items.length;
  dessinerCommuns();
  list.classList.toggle("has-files", items.length > 0);
  $("#all").disabled = !items.some((i) => i.target && ["idle", "error"].includes(i.state));
  $("#zip").disabled = zipEnCours || !items.some((i) => i.state === "done");
  $("#clear").disabled = !items.length || items.some((i) => ["uploading", "working"].includes(i.state));
}

$("#all").onclick = () => items.filter((i) => ["idle", "error"].includes(i.state)).forEach(start);
$("#clear").onclick = () => [...items].forEach(remove);
$("#zip").onclick = (e) => zipper(e.currentTarget, items.filter((i) => i.state === "done").map((i) => i.jobId));
// Une seule file sur le serveur pour les trois pages : leurs trois boutons Pause disent la même chose.
function montrerPause(pause) {
  pauseFile = pause;
  document.querySelectorAll(".pause-file").forEach((b) => {
    b.textContent = pause ? "Reprendre la file" : "Mettre la file en pause";
    b.setAttribute("aria-pressed", pause);
  });
}
document.querySelectorAll(".pause-file").forEach((b) => b.onclick = () => api("/api/file", {
  method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pause: !pauseFile }),
}).then((r) => montrerPause(r.pause)).catch(() => {}));
api("/api/file").then((r) => montrerPause(r.pause)).catch(() => {});

$("#quit").onclick = async () => {
  const occupe = items.some((i) => ["uploading", "working"].includes(i.state)) || liens.some((i) => i.state === "working")
    || [...assets, ...ateliers.flatMap((a) => a.images)].some((a) => ["attente", "working"].includes(a.state));
  if (occupe && !confirm("Des conversions ou des téléchargements sont en cours. Fermer Fily quand même ?")) return;
  await fetch("/api/quit", { method: "POST" }).catch(() => {});
  $("#bye").hidden = false;
};

// --- glisser-déposer sur toute la fenêtre ----------------------------------------------------------------------
const zone = () => ({ "#pdf": $("#drop-pdf"), "#texte": $("#drop-texte"), "#retoucher": $("#drop-retoucher"), "#couper": $("#drop-couper"), "#sous-titres": $("#drop-st"), "#detourer": $("#drop-detour"), "#filigrane": $("#drop-filigrane"), "#alleger": $("#drop-allege"), "#unreal": $("#drop-ue"), "#identifier": $("#drop-id") }[location.hash] || $("#drop"));   // pages qui ont la leur
$("#picker").onchange = (e) => { add([...e.target.files]); e.target.value = ""; };
let depth = 0;
addEventListener("dragenter", (e) => { if (e.dataTransfer.types.includes("Files")) { depth++; zone().classList.add("over"); } });
addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; zone().classList.remove("over"); } });
addEventListener("dragover", (e) => e.preventDefault());
addEventListener("drop", (e) => {
  e.preventDefault();
  depth = 0;
  zone().classList.remove("over");
  if (!e.dataTransfer.files.length) return;
  if (location.hash === "#unreal") return ajouterUe([...e.dataTransfer.files]);
  if (location.hash === "#pdf") return ajouterPdf([...e.dataTransfer.files]);
  if (location.hash === "#texte") return ouvrirTexte(e.dataTransfer.files[0]);
  if (location.hash === "#retoucher") return ouvrirRetouche(e.dataTransfer.files[0]);
  if (location.hash === "#couper") return ajouterCoupe([...e.dataTransfer.files]);
  if (location.hash === "#sous-titres") return ouvrirSt(e.dataTransfer.files[0]);
  if (location.hash === "#detourer") return detourage.deposer([...e.dataTransfer.files]);
  if (location.hash === "#filigrane") return ajouterFiligrane([...e.dataTransfer.files]);
  if (location.hash === "#alleger") return allegement.deposer([...e.dataTransfer.files]);
  if (location.hash === "#identifier") return identifier([...e.dataTransfer.files]);
  add([...e.dataTransfer.files]);
  if (["#telecharger", "#parametres", "#faq"].includes(location.hash)) location.hash = "#convertir";   // déposés ailleurs : vers la conversion
});
refresh();
