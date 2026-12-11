// Colonne latérale : version, formats pris en charge par famille.
api("/api/info").then(({ version, formats, unreal, limite: max, travail, menager }) => {
  montrerLimite(max);
  montrerMenager(menager);
  document.querySelectorAll(".dossier-temp").forEach((d) => { d.textContent = `Dossier : ${travail}`; });
  if (unreal === false) {   // partie Unreal non installée : sa page disparaît
    unrealInstalle = false;
    $('.pages a[href="#unreal"]').hidden = true;
    if (location.hash === "#unreal") location.hash = "#convertir";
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
}).catch(() => {});
