// Page Alléger : chaque fichier déposé est réduit à ce que le site demande (poids, formats, pixels) ; changer une
// exigence refait les fichiers qu'elle concerne (voir commun/atelier.js).
const formulaire = $("#exigences");

// Ce que le formulaire demande, ou une erreur à montrer.
function exigences() {
  const champ = (n) => formulaire.elements[n], poids = Number(champ("poids").value), cote = champ("cote").value.trim();
  const formats = [...formulaire.querySelectorAll("[name=format]:checked")].map((c) => c.value);
  if (!(poids > 0)) throw new Error("Indiquez un poids supérieur à zéro.");
  if (!formats.length) throw new Error("Choisissez au moins un format.");
  if (champ("cote").validity.badInput || cote && !(Number.isInteger(+cote) && +cote > 0)) throw new Error("Indiquez un nombre entier de pixels.");
  // 1 Mo = 1 000 000 octets : le compte le plus strict des deux en usage, il passe donc partout
  return { poids: Math.max(1, Math.floor(poids * (champ("unite").value === "Mo" ? 1e6 : 1e3))), formats, cote: cote ? +cote : null, reduire: champ("reduire").checked };
}

// La part des exigences qui compte pour un fichier : changer un format d'image ne refait pas une vidéo.
const FORMATS = { image: ["jpg", "png", "webp", "avif", "pdf"], video: ["mp4", "webm", "mov", "mkv"], audio: ["mp3", "m4a", "ogg"] };
function demande(e, famille) {
  const visuel = famille === "image" || famille === "video";
  return JSON.stringify([e.poids, e.formats.filter((f) => (FORMATS[famille] || []).includes(f)), visuel && e.cote, famille !== "audio" && e.reduire]);
}

// Un MP4 sans image dépend aussi des formats de son : il est refait à chaque changement.
const sonSeul = (i) => i.famille === "video" && i.job?.bilan.genre === "son";

// Lignes du bilan : [tout va bien, texte]. Seul le serveur sait ce qu'il a fait.
function bilanAllege(job) {
  const b = job.bilan, dim = ([l, h]) => `${l} × ${h}`, format = b.format.toUpperCase(), garde = b.format === b.format_avant ? ", comme l'original" : "";
  if (b.intacte) return [[true, "Déjà conforme : le fichier est laissé tel quel"], [true, `${format}, ${fmtSize(job.size)}${b.apres ? `, ${dim(b.apres)} pixels` : ""}`]];
  const lignes = [[true, `Poids : ${fmtSize(job.taille)} avant, ${fmtSize(job.size)} après`]];
  if (b.genre === "image") lignes.push([true, `Format : ${format}${garde}, ${b.qualite ? `qualité ${b.qualite} sur 100` : "sans perte"}`]);
  if (b.genre === "video") lignes.push([true, `Format : ${format}${garde}, ${b.debit ? `${b.debit.toLocaleString("fr")} kbit/s` : "image d'origine"}`]);
  if (b.genre === "son") lignes.push([true, `Format : ${format}${garde}, ${b.debit} kbit/s`]);
  if (b.genre === "pdf" || b.genre === "office") lignes.push([true, b.images ? `${b.images} image${b.images > 1 ? "s allégées" : " allégée"}, texte intact` : "Mieux compressé, sans rien perdre"]);
  if (b.genre === "stl") lignes.push([true, "Version binaire, avec les mêmes triangles"]);
  if (b.apres) lignes.push([dim(b.avant) === dim(b.apres), `Dimensions : ${dim(b.apres)} pixels${dim(b.avant) === dim(b.apres) ? ", inchangées" : ` au lieu de ${dim(b.avant)}`}`]);
  if (b.blanc) lignes.push([false, "La transparence est devenue un fond blanc : acceptez PNG ou WEBP pour la garder"]);
  if (b.pochette_retiree) lignes.push([false, "La pochette de l'album a été retirée pour tenir dans le poids"]);
  return lignes;
}

const allegement = atelier("allege", {
  titre: "Fily : fichier allégé",
  nouvelle: () => ({}),
  refus: (t) => t.refus_alleger,
  apercu: (job) => job.bilan.apercu,
  remplir(fd, it) {
    const e = exigences();
    it.demande = demande(e, it.famille);
    fd.append("exigences", JSON.stringify(e));
  },
  travail: (job) => ["Recherche de la meilleure qualité…", job.progress],
  fini: (job) => job.bilan.intacte ? "Déjà conforme" : `${fmtSize(job.taille)} → ${fmtSize(job.size)}, ${job.bilan.format.toUpperCase()}`,
  blanc: (it) => it.job.bilan.blanc,
  montrer(panneau, it) {
    const liste = panneau.querySelector(".bilan"), son = panneau.querySelector("audio");
    son.hidden = it.state !== "done" || it.job.bilan.genre !== "son";
    const adresse = son.hidden ? "" : `/api/download/${it.jobId}`;
    if ((son.getAttribute("src") || "") !== adresse) { son.pause(); if (adresse) son.src = adresse; else son.removeAttribute("src"); }
    liste.hidden = it.state !== "done";
    if (!liste.hidden) liste.replaceChildren(...bilanAllege(it.job).map(([bien, texte]) => Object.assign(document.createElement("li"), { className: bien ? "" : "attention", textContent: texte })));
  },
});

let attenteExigences;
formulaire.oninput = () => {
  let erreur = "", voulu;
  try { voulu = exigences(); } catch (e) { erreur = e.message; }
  $("#erreur-exigences").textContent = erreur;
  clearTimeout(attenteExigences);
  if (!erreur) attenteExigences = setTimeout(() => allegement.images.filter((i) => i.file instanceof Blob && !(i.famille && !sonSeul(i) && i.demande === demande(voulu, i.famille))).forEach(allegement.lancer), 700);   // frappe finie
};
formulaire.onsubmit = (e) => e.preventDefault();
