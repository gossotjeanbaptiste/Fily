// Colonne latérale : version, formats pris en charge par famille.
api("/api/info").then(async ({ version, formats, unreal, sous_titres, travail }) => {
  if (document.readyState === "loading") await new Promise((r) => addEventListener("DOMContentLoaded", r));   // les scripts d'après servent ici
  document.querySelectorAll(".dossier-temp").forEach((d) => { d.textContent = `Dossier : ${travail}`; });
  if (unreal === false) {   // partie Unreal non installée : sa page disparaît
    unrealInstalle = false;
    $('.pages a[href="#unreal"]').hidden = true;
    if (location.hash === "#unreal") location.hash = "#convertir";
    placerOnglet();
  }
  if (sous_titres) modelesSt(sous_titres);
  else {   // partie Sous-titres automatiques non installée
    $('.pages a[href="#sous-titres"]').hidden = true;
    if (location.hash === "#sous-titres") location.hash = "#convertir";
    placerOnglet();
  }
  $("#version").textContent = `v${version}`;
  $("#families").innerHTML = Object.entries(formats).filter(([fam]) => fam !== "unreal").map(([fam, f]) => {   // Unreal : sa page
    const entrees = f.in.filter((e) => !SYNONYMES.includes(e));
    let sorties = f.out.filter((o) => !entrees.includes(o)).map((o) => o.toUpperCase());
    if (fam === "video") sorties = sorties.filter((o) => o === "GIF").concat("audio");   // MP3, WAV… regroupés
    const chips = entrees.map((e) => `<span class="chip">${e.toUpperCase()}</span>`)
      .concat(sorties.map((o) => `<span class="chip">vers ${o}</span>`));
    return `<div style="--fam:var(--${fam})"><dt><i></i>${LABELS[fam] || fam}</dt><dd>${chips.join("")}</dd></div>`;
  }).join("");
  // page Formats : le tableau complet, entrées et sorties exactes de chaque famille
  const notes = { unreal: "selon le contenu", data: "PDF : un classeur, avec LibreOffice", bureautique: "avec LibreOffice" };
  const puces = (l) => l.map((e) => `<span class="chip">${e.toUpperCase()}</span>`).join(" ");   // espaces : la ligne peut se couper
  $("#tous-formats tbody").innerHTML = Object.entries(formats).map(([fam, f]) => {
    const sorties = puces(fam === "unreal" ? ["png", "glb", "wav", "json"] : f.out) + (notes[fam] ? `<span class="note">${notes[fam]}</span>` : "");
    return `<tr style="--fam:var(--${fam})"><th scope="row"><i></i>${LABELS[fam] || fam}</th>`
      + `<td>${puces(f.in.filter((e) => !SYNONYMES.includes(e)))}</td><td>${sorties}</td></tr>`;
  }).join("");
}).catch(() => {});
