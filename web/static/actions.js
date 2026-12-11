// Barre d'outils, bouton Quitter et glisser-déposer sur toute la fenêtre (chargé en dernier).
function refresh() {
  $("#count").textContent = items.length;
  list.classList.toggle("has-files", items.length > 0);
  $("#all").disabled = !items.some((i) => i.target && ["idle", "error"].includes(i.state));
  $("#zip").disabled = !items.some((i) => i.state === "done");
  $("#clear").disabled = !items.length || items.some((i) => ["uploading", "working"].includes(i.state));
}

$("#all").onclick = () => items.filter((i) => ["idle", "error"].includes(i.state)).forEach(start);
$("#clear").onclick = () => [...items].forEach(remove);
$("#zip").onclick = () => zipper(items.filter((i) => i.state === "done").map((i) => i.jobId));
$("#quit").onclick = async () => {
  const occupe = items.some((i) => ["uploading", "working"].includes(i.state)) || liens.some((i) => i.state === "working");
  if (occupe && !confirm("Des conversions ou des téléchargements sont en cours. Fermer Fily quand même ?")) return;
  await fetch("/api/quit", { method: "POST" }).catch(() => {});
  $("#bye").hidden = false;
};

// --- glisser-déposer sur toute la fenêtre ----------------------------------------------------------------------
const drop = $("#drop");
$("#picker").onchange = (e) => { add([...e.target.files]); e.target.value = ""; };
let depth = 0;
addEventListener("dragenter", (e) => { if (e.dataTransfer.types.includes("Files")) { depth++; drop.classList.add("over"); } });
addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; drop.classList.remove("over"); } });
addEventListener("dragover", (e) => e.preventDefault());
addEventListener("drop", (e) => {
  e.preventDefault();
  depth = 0;
  drop.classList.remove("over");
  if (!e.dataTransfer.files.length) return;
  add([...e.dataTransfer.files]);
  if (location.hash === "#telecharger") location.hash = "#convertir";   // déposés sur la page Télécharger : vers la conversion
});
refresh();
