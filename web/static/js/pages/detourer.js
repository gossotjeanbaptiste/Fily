// Page Détourer : le fond des images déposées est enlevé tout seul (voir commun/atelier.js).
const SORTIES_DETOUR = ["png", "webp", "avif", "tiff", "gif", "ico", "jpg", "bmp", "pdf"];
const FOND_BLANC = ["jpg", "bmp", "pdf"];   // sorties sans transparence
let sortieDetour = "png";    // dernier format choisi : celui des images suivantes

const detourage = atelier("detour", {
  titre: "Fily : image détourée",
  nouvelle: () => ({ target: sortieDetour }),
  remplir(fd, it) { fd.append("target", it.target); fd.append("fond", "1"); },
  // un pourcentage n'arrive que pendant la récupération du modèle, à la toute première image
  travail: (job) => job.progress == null ? ["Détourage…"] : ["Première fois : récupération du modèle", job.progress],
  fini: (job) => `Terminé, ${fmtSize(job.size)}`,
  refus: (t) => t.error || (t.family === "image" ? "" : "Ce n'est pas une image."),
  apercu: () => true,
  blanc: (it) => FOND_BLANC.includes(it.target),
  montrer(panneau, it, occupe, relancable) {
    const menu = panneau.querySelector("select");
    menu.value = it.target;
    menu.disabled = occupe || !relancable;
  },
});
const menuDetour = $("#detour").querySelector("select");
menuDetour.append(...SORTIES_DETOUR.map((x) => new Option(`${x.toUpperCase()}, fond ${FOND_BLANC.includes(x) ? "blanc" : "transparent"}`, x)));
menuDetour.onchange = (e) => { const it = detourage.vue(); sortieDetour = it.target = e.target.value; detourage.lancer(it); };
