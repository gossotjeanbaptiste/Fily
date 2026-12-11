// Page Licences : recherche dans les composants, et lecture du texte complet d'une licence dans une fenêtre.
const recherche = document.querySelector("#recherche"), compte = document.querySelector("#compte");
const fenetre = document.querySelector("#texte"), contenu = document.querySelector("#texte-contenu");
const onglets = document.querySelector("#texte-fichiers"), textes = new Map();

cascade(document, ".licences > :not(.groupe-licences), .groupe-licences > h2, .composants li");

recherche.addEventListener("input", () => {
  const mots = recherche.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  let n = 0;
  document.querySelectorAll(".groupe-licences").forEach((g) => {
    let vus = 0;
    g.querySelectorAll("li").forEach((li) => {
      const ok = mots.every((m) => li.dataset.cherche.includes(m));
      li.hidden = !ok;
      vus += ok;
    });
    g.hidden = !vus;
    n += vus;
  });
  compte.textContent = `${n} composant${n > 1 ? "s" : ""}`;
  document.querySelector("#vide").hidden = n > 0;
});

async function montrer(fichier) {
  onglets.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.fichier === fichier));
  contenu.textContent = "Chargement…";
  if (!textes.has(fichier)) {
    const r = await fetch(`/licences/${fichier.split("/").map(encodeURIComponent).join("/")}`);
    textes.set(fichier, r.ok ? await r.text() : "Texte introuvable : réinstallez Fily.");
  }
  contenu.textContent = textes.get(fichier);
  contenu.scrollTop = 0;
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-fichiers]");
  if (!b) return;
  const fichiers = b.dataset.fichiers.split("|");
  document.querySelector("#texte-titre").textContent = b.dataset.nom;
  document.querySelector("#texte-licence").textContent = b.dataset.licence;
  onglets.innerHTML = "";
  onglets.hidden = fichiers.length < 2;
  fichiers.forEach((f) => {
    const o = document.createElement("button");
    o.type = "button";
    o.className = "onglet-fichier";
    o.dataset.fichier = f;
    o.textContent = f.split("/").pop();
    o.addEventListener("click", () => montrer(f));
    onglets.append(o);
  });
  fenetre.showModal();
  montrer(fichiers[0]);
});
fenetre.querySelector(".fermer").addEventListener("click", () => fenetre.close());
fenetre.addEventListener("click", (e) => { if (e.target === fenetre) fenetre.close(); });   // clic à côté du cadre
