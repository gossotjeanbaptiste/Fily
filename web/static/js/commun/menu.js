// Menu des pages : le même bouton le réduit en icônes (choix gardé dans ce navigateur), ou l'ouvre sur une fenêtre étroite.
const menu = $(".menu"), boutonMenu = $("#plier"), etroit = matchMedia("(max-width: 1000px)");

function majMenu() {
  const reduit = document.documentElement.classList.contains("menu-reduit"), ouvert = etroit.matches ? menu.classList.contains("ouvert") : !reduit;
  const texte = etroit.matches ? (ouvert ? "Fermer le menu" : "Ouvrir le menu") : reduit ? "Agrandir le menu" : "Réduire le menu";
  boutonMenu.title = boutonMenu.querySelector("span").textContent = texte;
  boutonMenu.setAttribute("aria-expanded", ouvert);
}

function fermerMenu() { menu.classList.remove("ouvert"); majMenu(); }

boutonMenu.onclick = () => {
  if (etroit.matches) menu.classList.toggle("ouvert");
  else localStorage.setItem("fily-menu", document.documentElement.classList.toggle("menu-reduit") ? "reduit" : "ouvert");
  majMenu();
  placerOnglet();
};
document.addEventListener("click", (e) => { if (!menu.contains(e.target) || e.target.closest(".pages a")) fermerMenu(); });
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !menu.classList.contains("ouvert")) return;
  fermerMenu();
  boutonMenu.focus();
});
etroit.onchange = fermerMenu;
majMenu();
