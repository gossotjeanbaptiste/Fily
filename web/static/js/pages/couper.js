// Page Couper : les vidéos se mettent bout à bout dans l'ordre de la liste, un son se coupe seul. Le fichier se lit directement
// depuis le disque (rien à attendre du serveur), et les deux poignées de la frise, les temps écrits et « Début ici » / « Fin
// ici » règlent le même passage. Une vidéo que le navigateur ne sait pas lire (AVI, WMV…) est montrée par des images fixes,
// faites par le serveur.
let clipsCoupe = [];          // { id, nom, file, duree, debut, fin, video, definition, tour, place, lisible, el }
let coupe = null;             // celui de la liste qui est à l'écran, avec { lecteur, url } ; lecteur : <video> ou <audio>, null si illisible
let ajoutsCoupe = Promise.resolve(), imageCoupe = null, arretCoupe = false, clipGlisse = null;
const FORMES_COUPE = { vertical: 9 / 16, carre: 1 };   // comme media.CADRAGES
const formCoupe = $("#creer-coupe"), nouvelleCoupe = creation($("#creation-coupe"), "Fily : passage coupé");

// 3 723,46 s donne « 1:02:03,4 » : au dixième, sans arrondir au-delà de la durée du fichier
function ecrireTemps(s) {
  const dixiemes = Math.floor(s * 10 + 1e-6), m = Math.floor(dixiemes / 600), reste = String((dixiemes % 600) / 10).replace(".", ","), virgule = document.documentElement?.lang === "en" ? "." : ",";
  const deux = (n) => String(n).padStart(2, "0"), secondes = reste.split(",")[0].padStart(2, "0") + virgule + (reste.split(",")[1] || "0");
  return m >= 60 ? `${Math.floor(m / 60)}:${deux(m % 60)}:${secondes}` : `${m}:${secondes}`;
}
// « 1:02,5 », « 62.5 » ou « 1:02:03 » en secondes ; NaN si ce n'est pas un temps
function lireTemps(texte) {
  const parts = texte.trim().replace(",", ".").split(":");
  if (parts.length > 3 || !parts.every((p) => /^\d+(\.\d*)?$/.test(p))) return NaN;
  return parts.reduce((total, p) => total * 60 + Number(p), 0);
}

function reglerCoupe(borne, valeur, montrer = true) {
  if (!Number.isFinite(valeur)) return dessinerCoupe();   // temps illisible : l'ancien revient
  const { debut, fin, duree } = coupe, ecart = Math.min(0.1, duree);
  coupe[borne] = borne === "debut" ? Math.max(0, Math.min(valeur, fin - ecart)) : Math.min(duree, Math.max(valeur, debut + ecart));
  changerCoupe();
  if (montrer) montrerCoupe(coupe[borne]);
}

function montrerCoupe(instant) {
  if (coupe.lecteur) { arretCoupe = false; coupe.lecteur.pause(); coupe.lecteur.currentTime = instant; return; }
  if (!coupe.video) return;
  clearTimeout(imageCoupe);   // pendant un glissement, une seule image : la dernière
  const { id } = coupe;
  imageCoupe = setTimeout(() => { if (coupe?.id === id) $("#ecran-coupe img").src = `/api/couper/image/${id}/${Math.min(instant, coupe.duree - 0.1).toFixed(1)}`; }, 150);
}

function dessinerCoupe() {
  const { debut, fin, duree } = coupe, place = (s) => `calc(6px + ${s / duree} * (100% - 12px))`;   // 6 px : demi-poignée
  for (const [borne, valeur] of [["debut", debut], ["fin", fin]]) {
    const curseur = $(`#${borne}-coupe`);
    curseur.max = duree;
    curseur.value = valeur;
    curseur.setAttribute("aria-valuetext", ecrireTemps(valeur));
    $(`#temps-${borne}`).value = ecrireTemps(valeur);
  }
  $("#garde-coupe").style.left = place(debut);
  $("#garde-coupe").style.right = `calc(100% - ${place(fin)})`;
  $("#longueur-coupe").textContent = `Gardé : ${ecrireTemps(fin - debut + 1e-6)}`;
  dessinerReglagesCoupe();
}

// Un seul passage, image et son laissés tels quels : la coupe d'une seule vidéo, qui sait garder la qualité d'origine.
const simpleCoupe = () => { const { cadrage, son } = formCoupe.elements; return clipsCoupe.length === 1 && cadrage.value === "origine" && !coupe.tour && son.value === "garder"; };

function dessinerReglagesCoupe() {
  const { cadrage, place, tour, facon } = formCoupe.elements, plusieurs = clipsCoupe.length > 1, { video, definition } = coupe;
  $("#clips-coupe").hidden = $("#reglages-coupe").hidden = !video;
  $("#son-coupe").hidden = video;
  $("#lancer-coupe").textContent = plusieurs ? `Assembler les ${clipsCoupe.length} vidéos` : video && !simpleCoupe() ? "Créer la vidéo" : "Couper";
  if (!video) return;
  $("#compte-coupe").textContent = `${clipsCoupe.length} vidéo${plusieurs ? "s" : ""}, ${ecrireTemps(clipsCoupe.reduce((t, c) => t + c.fin - c.debut, 0) + 1e-6)} en tout`;
  clipsCoupe.forEach((c) => {
    c.el.classList.toggle("actif", c === coupe);
    c.el.bouton.setAttribute("aria-pressed", c === coupe);
    c.el.passage.textContent = `${ecrireTemps(c.debut)} à ${ecrireTemps(c.fin)}`;
  });
  $("#dit-tour-coupe").textContent = plusieurs ? "Tourner cette vidéo" : "Tourner";
  $("#facon-coupe").hidden = !simpleCoupe();
  $("#dit-facon").textContent = facon.value === "precis" ? "Réencodé, plus long." : "Qualité d'origine, mais peut commencer quelques secondes plus tôt.";
  tour.value = String(coupe.tour);
  place.value = coupe.place * 100;
  const [l, h] = coupe.tour % 180 ? [definition[1], definition[0]] : definition, image = l / h, forme = FORMES_COUPE[cadrage.value] || image;
  $("#champ-place").hidden = Math.abs(forme / image - 1) < .01;   // déjà à ces proportions : rien à placer
  const cadre = $("#ecran-coupe .cadre-video"), fenetre = $("#ecran-coupe .fenetre"), part = [Math.min(1, forme / image), Math.min(1, image / forme)];
  cadre.style.setProperty("--image", image);
  cadre.dataset.tour = coupe.tour;
  fenetre.hidden = $("#champ-place").hidden;
  Object.assign(fenetre.style, { width: `${part[0] * 100}%`, height: `${part[1] * 100}%`, left: `${(1 - part[0]) * coupe.place * 100}%`, top: `${(1 - part[1]) * coupe.place * 100}%` });
  if (coupe.lecteur) coupe.lecteur.controls = !coupe.tour;   // couchées avec l'image, les commandes ne servent plus : « Lire le passage » reste
}

function changerCoupe() {   // la vidéo déjà créée ne correspond plus
  nouvelleCoupe.vider();
  dessinerCoupe();
}

// L'image dans son cadre : la rotation et la partie gardée s'y dessinent.
function poserEcran(el) {
  if (!coupe.video) return $("#ecran-coupe").replaceChildren(el);
  const cadre = document.createElement("div"), fenetre = document.createElement("span");
  cadre.className = "cadre-video";
  fenetre.className = "fenetre";
  cadre.append(el, fenetre);
  $("#ecran-coupe").replaceChildren(cadre);
}

function sansLecture() {
  if (!coupe?.lecteur) return;
  coupe.lecteur = null;
  coupe.lisible = false;
  if (coupe.video) poserEcran(Object.assign(new Image(), { alt: "Image de la vidéo à l'endroit choisi" })); else $("#ecran-coupe").replaceChildren();
  $("#note-coupe").textContent = coupe.video ? "Votre navigateur ne sait pas lire ce format : Fily montre une image à l'endroit choisi." : "Votre navigateur ne sait pas lire ce format, mais Fily peut le couper.";
  $("#note-coupe").hidden = false;
  document.querySelectorAll(".lecture").forEach((b) => { b.hidden = true; });
  dessinerCoupe();
  montrerCoupe(coupe.debut);
}

function voirClip(clip) {
  if (coupe) URL.revokeObjectURL(coupe.url);
  coupe = clip;
  $("#travail-couper").hidden = !clip;
  if (!clip) return $("#ecran-coupe").replaceChildren();
  const { video, file } = clip, lecteur = document.createElement(video ? "video" : "audio");
  Object.assign(clip, { lecteur, url: URL.createObjectURL(file) });
  $("#nom-coupe").textContent = clip.nom;   // nom venu du fichier : jamais en HTML
  $("#infos-coupe").textContent = `${video ? `${clip.definition.join(" × ")}, ` : ""}${ecrireTemps(clip.duree)}`;
  $("#note-coupe").hidden = true;
  document.querySelectorAll(".lecture").forEach((b) => { b.hidden = false; });
  poserEcran(lecteur);
  if (!clip.lisible) return sansLecture();   // déjà essayé
  Object.assign(lecteur, { controls: true, preload: "auto", src: clip.url });
  const encore = () => coupe?.lecteur === lecteur;
  lecteur.onerror = () => encore() && sansLecture();
  lecteur.onloadedmetadata = () => {
    if (!encore()) return;
    if (video && !lecteur.videoWidth) return sansLecture();   // seul le son serait lu
    if (clip.debut) lecteur.currentTime = clip.debut;
  };
  lecteur.ontimeupdate = () => {
    if (!encore()) return;
    $("#tete-coupe").style.left = `calc(6px + ${Math.min(1, lecteur.currentTime / clip.duree)} * (100% - 12px))`;
    if (arretCoupe && lecteur.currentTime >= clip.fin) { arretCoupe = false; lecteur.pause(); }
  };
  dessinerCoupe();
}

// --- liste des vidéos -------------------------------------------------------------------------------------------
function ligneClip(clip) {
  const el = document.createElement("li"), poignee = document.createElement("button"), vue = new Image(), bouton = document.createElement("button"), passage = document.createElement("span");
  const croix = $("#row-detour").content.querySelector(".rm").cloneNode(true);
  Object.assign(poignee, { type: "button", className: "poignee", textContent: "⠿", title: "Glisser pour déplacer" });
  poignee.setAttribute("aria-label", `Déplacer ${clip.nom}, avec les flèches haut et bas`);
  poignee.onkeydown = (e) => {
    const sens = { ArrowUp: -1, ArrowDown: 1 }[e.key];
    if (!sens) return;
    e.preventDefault();
    deplacerClip(clip, clipsCoupe.indexOf(clip) + sens);
    poignee.focus();
  };
  Object.assign(vue, { alt: "", src: `/api/couper/image/${clip.id}/0.0`, draggable: false });
  Object.assign(bouton, { type: "button", className: "nom", textContent: clip.nom, onclick: () => voirClip(clip) });
  croix.onclick = () => retirerClip(clip);
  Object.assign(el, { bouton, passage, draggable: true });
  el.ondragstart = (e) => { clipGlisse = clip; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ""); };
  el.ondragend = () => { clipGlisse = null; };
  el.ondragover = () => { if (clipGlisse && clipGlisse !== clip) deplacerClip(clipGlisse, clipsCoupe.indexOf(clip)); };   // la liste se range pendant le geste
  el.append(poignee, vue, bouton, passage, croix);
  return el;
}

function deplacerClip(clip, rang) {
  if (rang < 0 || rang >= clipsCoupe.length) return;
  clipsCoupe = clipsCoupe.filter((c) => c !== clip);
  clipsCoupe.splice(rang, 0, clip);
  $("#liste-coupe").replaceChildren(...clipsCoupe.map((c) => c.el));
  changerCoupe();
}

function retirerClip(clip) {
  const rang = clipsCoupe.indexOf(clip);
  oublier(clip.id);
  clipsCoupe = clipsCoupe.filter((c) => c !== clip);
  clip.el.remove();
  nouvelleCoupe.vider();
  if (clip === coupe) voirClip(clipsCoupe[Math.min(rang, clipsCoupe.length - 1)] || null); else dessinerCoupe();
}

function ajouterCoupe(files) { for (const file of files) ajoutsCoupe = ajoutsCoupe.then(() => recevoirCoupe(file)); }   // l'une après l'autre, dans l'ordre

async function recevoirCoupe(file) {
  const etat = $("#etat-coupe"), fd = new FormData();
  etat.classList.remove("error");
  etat.textContent = `Lecture de ${file.name}…`;
  fd.append("file", file);
  try {
    const recu = await api("/api/couper/ajouter", { method: "POST", body: fd }), video = Boolean(recu.definition);
    if (!video && clipsCoupe.length > 1) {
      oublier(recu.id);
      throw new Error("Un son se coupe seul. Retirez d'abord les vidéos de la liste.");
    }
    if (!video || coupe && !coupe.video) [...clipsCoupe].forEach(retirerClip);
    const clip = { id: recu.id, nom: file.name, file, duree: recu.duree, debut: 0, fin: recu.duree, video, definition: recu.definition, tour: 0, place: .5, lisible: true };
    clip.el = ligneClip(clip);
    clipsCoupe.push(clip);
    $("#liste-coupe").append(clip.el);
    etat.textContent = "";
    nouvelleCoupe.vider();
    if (coupe) dessinerCoupe(); else voirClip(clip);
  } catch (e) {
    etat.classList.add("error");
    etat.textContent = `${file.name} : ${e.message}`;
  }
}

for (const borne of ["debut", "fin"]) {
  $(`#${borne}-coupe`).oninput = (e) => reglerCoupe(borne, Number(e.target.value));
  $(`#temps-${borne}`).onchange = (e) => reglerCoupe(borne, lireTemps(e.target.value));
  $(`#ici-${borne}`).onclick = () => reglerCoupe(borne, coupe.lecteur.currentTime, false);
}
$("#lire-coupe").onclick = () => { coupe.lecteur.currentTime = coupe.debut; arretCoupe = true; coupe.lecteur.play().catch(() => {}); };
$("#picker-couper").onchange = (e) => { ajouterCoupe([...e.target.files]); e.target.value = ""; };
formCoupe.oninput = () => {
  const { place, tour } = formCoupe.elements;
  Object.assign(coupe, { place: place.value / 100, tour: Number(tour.value) });
  changerCoupe();
};
formCoupe.onsubmit = (e) => {
  e.preventDefault();
  const { facon, cadrage, son } = formCoupe.elements;
  if (!coupe.video || simpleCoupe()) return nouvelleCoupe.lancer("/api/couper/lancer", { id: coupe.id, debut: coupe.debut, fin: coupe.fin, precis: facon.value === "precis" });
  nouvelleCoupe.lancer("/api/couper/assembler", { clips: clipsCoupe.map(({ id, debut, fin, tour, place }) => ({ id, debut, fin, tour, place })), cadrage: cadrage.value, son: son.value });
};
addEventListener("pagehide", (e) => { if (!e.persisted) clipsCoupe.forEach((c) => oublier(c.id)); });
