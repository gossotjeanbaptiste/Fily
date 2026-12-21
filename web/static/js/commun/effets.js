// Effets de l'interface (présentation seulement, comme LMAgent) : entrée des blocs en cascade, onglet actif qui glisse,
// chiffres qui défilent jusqu'à leur valeur. Avec « mouvement réduit », tout s'affiche directement dans son état final.
const CALME = matchMedia("(prefers-reduced-motion: reduce)");
const RANG_MAX = 12;   // au-delà, les blocs arrivent ensemble : la cascade ne dure jamais plus d'un demi-seconde

// Les blocs de racine arrivent l'un après l'autre (--i = rang) ; relancé à chaque changement de page.
function cascade(racine, selecteur) {
  if (CALME.matches || !racine || document.querySelector(".intro")) return;   // sous l'écran d'ouverture : la page est déjà là quand il s'efface
  racine.querySelectorAll(selecteur).forEach((el, i) => {
    el.classList.remove("entre");
    el.style.setProperty("--i", Math.min(i, RANG_MAX));
    void el.offsetWidth;   // relance l'animation même si la classe était déjà là
    el.classList.add("entre");
  });
}

// Fond de l'onglet actif : une pastille glisse de l'ancien onglet vers le nouveau.
function placerOnglet() {
  const nav = document.querySelector(".pages"), actif = nav && nav.querySelector('a[aria-current="page"]');
  nav?.classList.toggle("sans-onglet", !actif);   // FAQ, Formats, Paramètres : aucun onglet de la barre n'est actif
  if (!actif) return;
  let pastille = nav.querySelector(".pastille");
  if (!pastille) {
    pastille = document.createElement("span");
    pastille.className = "pastille";
    pastille.setAttribute("aria-hidden", "true");
    nav.prepend(pastille);
    new ResizeObserver(placerOnglet).observe(nav);   // onglet Unreal masqué, fenêtre plus étroite
  }
  pastille.style.width = `${actif.offsetWidth}px`;
  pastille.style.transform = `translateX(${actif.offsetLeft - 3}px)`;   // 3 px : marge intérieure de la barre
  requestAnimationFrame(() => nav.classList.add("pret"));   // pas de glissement au premier affichage
}

// Remplace le texte d'un chiffre (« 7 », « 306 Ko ») en le faisant défiler depuis sa valeur précédente.
function chiffre(el, texte) {
  const lire = (t) => /^(\d+(?:[.,]\d+)?)(.*)$/.exec((t || "").trim());
  const fin = lire(texte), debut = lire(el.textContent);
  if (CALME.matches || !fin || !debut || fin[2] !== debut[2] || fin[1] === debut[1]) { el.textContent = texte; return; }
  const a = parseFloat(debut[1].replace(",", ".")), b = parseFloat(fin[1].replace(",", "."));
  const decimales = (fin[1].split(/[.,]/)[1] || "").length, sep = fin[1].includes(",") ? "," : ".";
  const t0 = performance.now(), duree = 600;
  const pas = (t) => {
    const p = Math.min(1, (t - t0) / duree), e = 1 - Math.pow(1 - p, 3);
    el.textContent = p < 1 ? (a + (b - a) * e).toFixed(decimales).replace(".", sep) + fin[2] : texte;
    if (p < 1) requestAnimationFrame(pas);
  };
  requestAnimationFrame(pas);
}

// Écran d'ouverture (index.html) : retiré une fois effacé, ou passé d'un clic ou d'une touche ; la page est déjà en
// place dessous (pas de seconde animation d'arrivée).
const intro = document.querySelector(".intro");
if (intro) {
  const finir = () => { if (!intro.isConnected) return; intro.remove(); removeEventListener("keydown", finir); };
  intro.addEventListener("animationend", (e) => { if (e.target === intro) finir(); });
  intro.addEventListener("click", finir);
  addEventListener("keydown", finir);
}
