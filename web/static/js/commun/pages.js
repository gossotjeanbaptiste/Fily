// Treize pages dans le même onglet : Convertir (l'accueil), PDF, Texte, Couper, Sous-titres, Détourer, Alléger, Télécharger une vidéo, Unreal, Identifier, Paramètres, FAQ et le guide des formats. Changer de page garde les listes.
function voirPage() {
  const page = ["#pdf", "#texte", "#couper", "#sous-titres", "#detourer", "#alleger", "#telecharger", "#unreal", "#identifier", "#parametres", "#faq", "#compression"].includes(location.hash) ? location.hash.slice(1) : "convertir";
  document.querySelectorAll("main[data-page]").forEach((m) => { m.hidden = m.dataset.page !== page; });
  document.querySelectorAll(".pages a").forEach((a) => (a.hash === `#${page}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  document.title = { pdf: "Fily, organiser des PDF", texte: "Fily, lire le texte d'une image", couper: "Fily, couper une vidéo ou un son", "sous-titres": "Fily, créer des sous-titres", detourer: "Fily, enlever le fond d'une image", alleger: "Fily, alléger des fichiers", telecharger: "Fily, télécharger une vidéo ou un son", unreal: "Fily, assets Unreal Engine", identifier: "Fily, identifier un fichier", parametres: "Fily, paramètres", faq: "Fily, questions fréquentes", compression: "Fily, quel format choisir" }[page]
    || "Fily, convertisseur de fichiers local";
  placerOnglet();
  document.querySelector(".reglages").toggleAttribute("aria-current", page === "parametres");
  document.querySelector(".aide").toggleAttribute("aria-current", page === "faq");
  document.querySelector(".guide").toggleAttribute("aria-current", page === "compression");
  cascade(document.querySelector(`main[data-page="${page}"]`), ".work > *, .side > *");
}
addEventListener("hashchange", () => { voirPage(); scrollTo(0, 0); });
voirPage();
