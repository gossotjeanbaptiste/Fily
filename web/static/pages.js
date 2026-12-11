// Deux pages dans le même onglet : Convertir (l'accueil) et Télécharger une vidéo. Changer de page garde les listes.
function voirPage() {
  const page = location.hash === "#telecharger" ? "telecharger" : "convertir";
  document.querySelectorAll("main[data-page]").forEach((m) => { m.hidden = m.dataset.page !== page; });
  document.querySelectorAll(".pages a").forEach((a) => (a.hash === `#${page}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  document.title = page === "telecharger" ? "Fily, télécharger une vidéo ou un son" : "Fily, convertisseur de fichiers local";
}
addEventListener("hashchange", () => { voirPage(); scrollTo(0, 0); });
voirPage();
