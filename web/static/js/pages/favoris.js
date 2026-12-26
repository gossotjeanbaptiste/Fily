// Réglages favoris de la page Alléger : un nom pour des exigences, réappliquées d'un clic. Gardés sur le PC par /api/parametres.
const zoneFavoris = $("#favoris"), nouveauFavori = $("#nouveau-favori"), nomFavori = $("#nom-favori"), erreurFavori = $("#erreur-favori");
let favoris = [];

// Les exigences du formulaire, telles que l'utilisateur les a écrites (2 Mo reste 2 Mo).
function reglagesAlleger() {
  const { cote, formats, reduire } = exigences();   // lève une erreur claire si le formulaire ne va pas
  return { poids: Number(formulaire.elements.poids.value), unite: formulaire.elements.unite.value, cote, formats, reduire };
}
const cleFavori = ({ poids, unite, cote, formats, reduire }) => JSON.stringify([poids, unite, cote, [...formats].sort(), reduire]);

function appliquerFavori(f) {
  const champ = formulaire.elements;
  champ.poids.value = f.poids;
  champ.unite.value = f.unite;
  champ.cote.value = f.cote ?? "";
  champ.reduire.checked = f.reduire;
  formulaire.querySelectorAll("[name=format]").forEach((c) => { c.checked = f.formats.includes(c.value); });
  formulaire.oninput();   // les fichiers déjà déposés sont refaits
  dessinerFavoris();
}

function dessinerFavoris() {
  let actuel = "";
  try { actuel = cleFavori(reglagesAlleger()); } catch { /* formulaire incomplet : aucun favori ne lui correspond */ }
  zoneFavoris.replaceChildren(...favoris.map((f) => {
    const bloc = document.createElement("span"), nom = document.createElement("button"), croix = $("#row-detour").content.querySelector(".rm").cloneNode(true);
    bloc.className = "favori";
    Object.assign(nom, { type: "button", className: "btn secondary", textContent: f.nom, onclick: () => appliquerFavori(f) });
    nom.setAttribute("aria-pressed", cleFavori(f) === actuel);
    croix.className = "btn secondary";
    croix.title = `Supprimer ${f.nom}`;
    croix.querySelector(".sr").textContent = croix.title;
    croix.onclick = () => garderFavoris(favoris.filter((x) => x !== f));
    bloc.append(nom, croix);
    return bloc;
  }));
}

// Enregistre toute la liste ; vrai si c'est fait. En cas d'échec, l'écran garde l'ancienne.
async function garderFavoris(liste) {
  erreurFavori.textContent = "";
  try {
    favoris = (await api("/api/parametres", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ favoris: liste }) })).favoris;
    dessinerFavoris();
    return true;
  } catch (e) { erreurFavori.textContent = e.message; return false; }
}

$("#garder-favori").onclick = () => {
  nouveauFavori.hidden = !nouveauFavori.hidden;
  $("#garder-favori").setAttribute("aria-expanded", !nouveauFavori.hidden);
  if (!nouveauFavori.hidden) nomFavori.focus();
};
nouveauFavori.onsubmit = async (e) => {
  e.preventDefault();
  const nom = nomFavori.value.trim();
  let reglages;
  try {
    if (!nom) throw new Error("Donnez un nom à ce favori.");
    reglages = reglagesAlleger();
    if (favoris.length >= 20 && !favoris.some((f) => f.nom.toLowerCase() === nom.toLowerCase())) throw new Error("20 favoris au plus : supprimez-en un.");
  } catch (err) { erreurFavori.textContent = err.message; return; }
  const neuf = { nom, ...reglages }, rang = favoris.findIndex((f) => f.nom.toLowerCase() === nom.toLowerCase());   // même nom : remplacé
  if (!await garderFavoris(rang < 0 ? [...favoris, neuf] : favoris.with(rang, neuf))) return;
  nomFavori.value = "";
  nouveauFavori.hidden = true;
  $("#garder-favori").setAttribute("aria-expanded", false);
};
nomFavori.oninput = () => { erreurFavori.textContent = ""; };
formulaire.addEventListener("input", dessinerFavoris);
api("/api/parametres").then((r) => { favoris = r.favoris; dessinerFavoris(); }).catch((e) => { erreurFavori.textContent = e.message; });
