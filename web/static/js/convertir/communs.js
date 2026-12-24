// Format commun : un menu par type de fichier au-dessus de la liste (« Images 50 : Tout en JPG »), dès qu'il y en a deux.
const communs = {};   // type de fichier -> format choisi dans son menu

function dessinerCommuns() {   // rappelé à chaque changement de la liste : sans refaire un menu, qui est peut-être ouvert
  const boite = $("#communs");
  for (const fam of Object.keys(LABELS)) {
    const groupe = items.filter((i) => i.family === fam && i.cibles);
    const cibles = [...new Set(groupe.flatMap((i) => i.cibles))];
    let bloc = boite.querySelector(`[data-family="${fam}"]`);
    if (groupe.length < 2 || cibles.length < 2) { delete communs[fam]; bloc?.remove(); continue; }
    if (!bloc) {
      bloc = document.createElement("label");
      bloc.dataset.family = fam;
      bloc.innerHTML = `<span>${LABELS[fam]} <span class="count"></span></span><select aria-label="${LABELS[fam]} : format commun"></select>`;
      bloc.querySelector("select").onchange = (e) => toutEn(fam, e.target.value);
      boite.append(bloc);
    }
    const menu = bloc.querySelector("select");
    bloc.querySelector(".count").textContent = groupe.length;
    if (menu.dataset.cibles !== String(cibles)) {
      menu.dataset.cibles = cibles;
      options(menu, [["", "Format par ligne"], ...cibles.map((c) => [c, `Tout en ${c.toUpperCase()}`])]);
    }
    menu.value = communs[fam] || "";
  }
  boite.hidden = !boite.children.length;
}

function toutEn(fam, cible) {
  communs[fam] = cible;
  items.filter((i) => i.family === fam).forEach(suivreCommun);
}

// Met une ligne au format commun de son type. Un fichier déjà dans ce format reste tel quel, « Tout convertir » le saute ;
// un fichier qui ne peut pas le prendre, ou en pleine conversion, garde son propre choix.
function suivreCommun(it) {
  const cible = communs[it.family];
  if (!cible || !it.cibles || cible === it.target || ["uploading", "working"].includes(it.state)) return;
  if (it.cibles.includes(cible)) return choisir(it, cible);
  if (it.ext !== cible) return;
  const menu = it.el.querySelector("select");
  if (!menu.querySelector('[value=""]')) menu.append(new Option(cible.toUpperCase(), ""));
  choisir(it, "");
}
