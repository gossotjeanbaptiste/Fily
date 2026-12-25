// Fond enlevé : la vignette montre le résultat, un clic l'ouvre en grand. Avant et après sont superposés ; la
// séparation se fait glisser sur l'image elle-même (un curseur invisible la couvre, qui marche aussi au clavier).
const fenetreApercu = $("#apercu");

function montrerVignette(it, id, blanc) {
  const thumb = it.el.querySelector(".thumb"), bouton = document.createElement("button"), img = new Image();
  rendreVignette(it);
  it.vignette = [...thumb.childNodes];
  img.alt = "";
  img.src = `/api/apercu/${id}/apres`;
  Object.assign(bouton, { type: "button", title: "Voir avant et après" });
  bouton.classList.toggle("blanc", blanc);
  bouton.setAttribute("aria-label", `Voir ${it.file.name} avant et après`);
  bouton.append(img);
  bouton.onclick = () => ouvrirApercu(it.file.name, id, blanc);
  thumb.replaceChildren(bouton);
}

function rendreVignette(it) {   // autre sortie choisie, ou ligne retirée : la vignette d'origine revient
  if (it.vignette) it.el.querySelector(".thumb").replaceChildren(...it.vignette);
  it.vignette = null;
}

function ouvrirApercu(nom, id, blanc) {
  $("#apercu-titre").textContent = nom;
  for (const vue of ["avant", "apres"]) fenetreApercu.querySelector(`.${vue}`).src = `/api/apercu/${id}/${vue}`;
  fenetreApercu.querySelector(".comparer").classList.toggle("blanc", blanc);
  separer(50);
  fenetreApercu.showModal();
}

function separer(valeur) {
  const curseur = fenetreApercu.querySelector("input");
  curseur.value = valeur;
  curseur.setAttribute("aria-valuetext", `${Math.round(valeur)} % avant`);
  fenetreApercu.querySelector(".comparer").style.setProperty("--part", `${valeur}%`);
}

fenetreApercu.querySelector("input").oninput = (e) => separer(e.target.value);
fenetreApercu.querySelector(".fermer").onclick = () => fenetreApercu.close();
fenetreApercu.onclick = (e) => { if (e.target === fenetreApercu) fenetreApercu.close(); };   // clic à côté
