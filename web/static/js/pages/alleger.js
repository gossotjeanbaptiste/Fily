// Page Alléger : chaque image déposée est réduite à ce que le site demande (poids, formats, pixels) ; changer une
// exigence refait toutes les images (voir commun/atelier.js).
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

// Lignes du bilan : [tout va bien, texte]. Seul le serveur sait ce qu'il a fait.
function bilanAllege(job) {
  const b = job.bilan, dim = ([l, h]) => `${l} × ${h}`, reduite = dim(b.avant) !== dim(b.apres);
  if (b.intacte) return [[true, "Déjà conforme : l'image est laissée telle quelle"], [true, `${b.format.toUpperCase()}, ${fmtSize(job.size)}, ${dim(b.apres)} pixels`]];
  return [
    [true, `Poids : ${fmtSize(job.taille)} avant, ${fmtSize(job.size)} après`],
    [true, `Format : ${b.format.toUpperCase()}${b.format === b.format_avant ? ", comme l'original" : ""}, ${b.qualite ? `qualité ${b.qualite} sur 100` : "sans perte"}`],
    [!reduite, `Dimensions : ${dim(b.apres)} pixels${reduite ? ` au lieu de ${dim(b.avant)}` : ", inchangées"}`],
    ...(b.blanc ? [[false, "La transparence est devenue un fond blanc : acceptez PNG ou WEBP pour la garder"]] : []),
  ];
}

const allegement = atelier("allege", {
  titre: "Fily : image allégée",
  nouvelle: () => ({}),
  remplir: (fd) => fd.append("exigences", JSON.stringify(exigences())),
  travail: () => ["Recherche de la meilleure qualité…"],
  fini: (job) => job.bilan.intacte ? "Déjà conforme" : `${fmtSize(job.taille)} → ${fmtSize(job.size)}, ${job.bilan.format.toUpperCase()}`,
  blanc: (it) => it.job.bilan.blanc,
  montrer(panneau, it) {
    const liste = panneau.querySelector(".bilan");
    liste.hidden = it.state !== "done";
    if (!liste.hidden) liste.replaceChildren(...bilanAllege(it.job).map(([bien, texte]) => Object.assign(document.createElement("li"), { className: bien ? "" : "attention", textContent: texte })));
  },
});

let attenteExigences;
formulaire.oninput = () => {
  let erreur = "";
  try { exigences(); } catch (e) { erreur = e.message; }
  $("#erreur-exigences").textContent = erreur;
  clearTimeout(attenteExigences);
  if (!erreur) attenteExigences = setTimeout(() => allegement.images.filter((i) => i.file instanceof Blob).forEach(allegement.lancer), 700);   // frappe finie
};
formulaire.onsubmit = (e) => e.preventDefault();
