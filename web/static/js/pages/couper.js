// Page Couper : le fichier se lit directement depuis le disque (rien à attendre du serveur), et les deux poignées de la
// frise, les temps écrits et « Début ici » / « Fin ici » règlent le même passage. Une vidéo que le navigateur ne sait pas
// lire (AVI, WMV…) est montrée par des images fixes, faites par le serveur.
let coupe = null;             // { id, nom, duree, debut, fin, video, lecteur, url } ; lecteur : <video> ou <audio>, null si illisible
let ouvertureCoupe = null, imageCoupe = null, arretCoupe = false;
const nouvelleCoupe = creation($("#creation-coupe"), "Fily : passage coupé");

// 3 723,46 s donne « 1:02:03,4 » : au dixième, sans arrondir au-delà de la durée du fichier
function ecrireTemps(s) {
  const dixiemes = Math.floor(s * 10 + 1e-6), m = Math.floor(dixiemes / 600), reste = String((dixiemes % 600) / 10).replace(".", ",");
  const deux = (n) => String(n).padStart(2, "0"), secondes = reste.split(",")[0].padStart(2, "0") + "," + (reste.split(",")[1] || "0");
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
  nouvelleCoupe.vider();
  dessinerCoupe();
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
}

function sansLecture() {
  if (!coupe?.lecteur) return;
  coupe.lecteur = null;
  $("#ecran-coupe").replaceChildren(...(coupe.video ? [Object.assign(new Image(), { alt: "Image de la vidéo à l'endroit choisi" })] : []));
  $("#note-coupe").textContent = coupe.video ? "Votre navigateur ne sait pas lire ce format : Fily montre une image à l'endroit choisi." : "Votre navigateur ne sait pas lire ce format, mais Fily peut le couper.";
  $("#note-coupe").hidden = false;
  document.querySelectorAll(".lecture").forEach((b) => { b.hidden = true; });
  montrerCoupe(coupe.debut);
}

function fermerCoupe() {
  if (!coupe) return;
  oublier(coupe.id);
  URL.revokeObjectURL(coupe.url);
  $("#ecran-coupe").replaceChildren();
  coupe = null;
}

async function ouvrirCoupe(file) {
  if (!file) return;
  const essai = ouvertureCoupe = {};
  nouvelleCoupe.vider();
  fermerCoupe();
  $("#travail-couper").hidden = true;
  $("#etat-coupe").classList.remove("error");
  $("#etat-coupe").textContent = `Lecture de ${file.name}…`;
  try {
    const fd = new FormData();
    fd.append("file", file);
    const recu = await api("/api/couper/ajouter", { method: "POST", body: fd });
    if (ouvertureCoupe !== essai) return oublier(recu.id);   // un autre fichier a été déposé entre-temps
    const video = Boolean(recu.definition), lecteur = document.createElement(video ? "video" : "audio");
    coupe = { id: recu.id, duree: recu.duree, debut: 0, fin: recu.duree, video, lecteur, url: URL.createObjectURL(file) };
    $("#etat-coupe").textContent = "";
    $("#nom-coupe").textContent = file.name;   // nom venu du fichier : jamais en HTML
    $("#infos-coupe").textContent = `${video ? `${recu.definition.join(" × ")}, ` : ""}${ecrireTemps(recu.duree)}`;
    $("#note-coupe").hidden = true;
    document.querySelectorAll(".lecture").forEach((b) => { b.hidden = false; });
    $("#facon-coupe").hidden = !video;
    $("#son-coupe").hidden = video;
    Object.assign(lecteur, { controls: true, preload: "auto", src: coupe.url });
    const encore = () => coupe?.lecteur === lecteur;
    lecteur.onerror = () => encore() && sansLecture();
    lecteur.onloadedmetadata = () => encore() && video && !lecteur.videoWidth && sansLecture();   // seul le son serait lu
    lecteur.ontimeupdate = () => {
      if (!encore()) return;
      $("#tete-coupe").style.left = `calc(6px + ${Math.min(1, lecteur.currentTime / coupe.duree)} * (100% - 12px))`;
      if (arretCoupe && lecteur.currentTime >= coupe.fin) { arretCoupe = false; lecteur.pause(); }
    };
    $("#ecran-coupe").replaceChildren(lecteur);
    $("#travail-couper").hidden = false;
    dessinerCoupe();
  } catch (e) {
    if (ouvertureCoupe !== essai) return;
    $("#etat-coupe").classList.add("error");
    $("#etat-coupe").textContent = e.message;
  }
}

for (const borne of ["debut", "fin"]) {
  $(`#${borne}-coupe`).oninput = (e) => reglerCoupe(borne, Number(e.target.value));
  $(`#temps-${borne}`).onchange = (e) => reglerCoupe(borne, lireTemps(e.target.value));
  $(`#ici-${borne}`).onclick = () => reglerCoupe(borne, coupe.lecteur.currentTime, false);
}
$("#lire-coupe").onclick = () => { coupe.lecteur.currentTime = coupe.debut; arretCoupe = true; coupe.lecteur.play().catch(() => {}); };
$("#picker-couper").onchange = (e) => { ouvrirCoupe(e.target.files[0]); e.target.value = ""; };
$("#creer-coupe").oninput = () => nouvelleCoupe.vider();
$("#creer-coupe").onsubmit = (e) => {
  e.preventDefault();
  nouvelleCoupe.lancer("/api/couper/lancer", { id: coupe.id, debut: coupe.debut, fin: coupe.fin, precis: $("#creer-coupe").elements.facon.value === "precis" });
};
addEventListener("pagehide", (e) => { if (!e.persisted) oublier(coupe?.id); });
