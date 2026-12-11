// Trois pages dans le même onglet : Convertir (l'accueil), Télécharger une vidéo et Unreal. Changer de page garde les listes.
function voirPage() {
  const page = ["#telecharger", "#unreal"].includes(location.hash) ? location.hash.slice(1) : "convertir";
  document.querySelectorAll("main[data-page]").forEach((m) => { m.hidden = m.dataset.page !== page; });
  document.querySelectorAll(".pages a").forEach((a) => (a.hash === `#${page}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  document.title = { telecharger: "Fily, télécharger une vidéo ou un son", unreal: "Fily, assets Unreal Engine" }[page]
    || "Fily, convertisseur de fichiers local";
  placerOnglet();
  cascade(document.querySelector(`main[data-page="${page}"]`), ".work > *, .side > *");
}
addEventListener("hashchange", () => { voirPage(); scrollTo(0, 0); });
voirPage();
