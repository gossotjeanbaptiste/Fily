// Page Retoucher : tout se règle ici, sur une image réduite ; le serveur refait les mêmes gestes sur l'image entière.
// Un rectangle { x, y, l, h } est en pixels de l'image entière, telle qu'elle est affichée (déjà tournée).
const RETOUCHE_MIN = 8;   // plus petit cadre ou zone, en pixels de l'image
const formRetouche = $("#form-retouche"), sceneRetouche = $("#scene-retouche"), cadreRetouche = $("#cadre-retouche");
const copieRetouche = creation($("#creation-retouche"), "Fily : image retouchée");
let imageRetouche = null;   // { id, nom, l, h, vue } : l et h avant toute rotation
let retouche = null;        // { tours, miroir, ratio, cadre, zones, largeur } ; largeur null : celle du cadre
let passeRetouche = [], gesteRetouche = null, essaiRetouche = null;

// --- géométrie --------------------------------------------------------------------------------------------------
const borner = (v, min, max) => Math.min(Math.max(v, min), Math.max(min, max));
const tourner = (b, L, H) => ({ x: H - b.y - b.h, y: b.x, l: b.h, h: b.l });   // image de L × H, un quart de tour à droite
const retourner = (b, L) => ({ ...b, x: L - b.x - b.l });
const deplacer = (b, dx, dy, L, H) => ({ ...b, x: Math.round(borner(b.x + dx, 0, L - b.l)), y: Math.round(borner(b.y + dy, 0, H - b.h)) });

function plusGrand(ratio, L, H) {   // le plus grand cadre de ces proportions, au milieu
  const l = Math.max(1, Math.round(Math.min(L, H * ratio))), h = Math.max(1, Math.round(Math.min(H, L / ratio)));
  return { x: Math.round((L - l) / 2), y: Math.round((H - h) / 2), l, h };
}

// Tire un bord ou un coin (prise : « n », « se »…) ; le bord ou le coin opposé ne bouge pas.
function etirer(b, prise, dx, dy, L, H, ratio) {
  const ouest = prise.includes("o"), nord = prise.includes("n"), droite = b.x + b.l, bas = b.y + b.h;
  const maxL = ouest ? droite : L - b.x, maxH = nord ? bas : H - b.y;
  let l = /[eo]/.test(prise) ? b.l + (ouest ? -dx : dx) : b.l, h = /[ns]/.test(prise) ? b.h + (nord ? -dy : dy) : b.h;
  if (ratio) {
    l = borner(Math.max(l, h * ratio), Math.max(RETOUCHE_MIN, RETOUCHE_MIN * ratio), Math.min(maxL, maxH * ratio));
    h = l / ratio;
  }
  l = Math.round(borner(l, Math.min(RETOUCHE_MIN, maxL), maxL));
  h = Math.round(borner(h, Math.min(RETOUCHE_MIN, maxH), maxH));
  return { x: ouest ? droite - l : b.x, y: nord ? bas - h : b.y, l, h };
}

const tailleRetouche = () => (retouche.tours % 2 ? [imageRetouche.h, imageRetouche.l] : [imageRetouche.l, imageRetouche.h]);

// --- affichage --------------------------------------------------------------------------------------------------
function placerRetouche(el, b) {
  const [L, H] = tailleRetouche();
  Object.assign(el.style, { left: `${100 * b.x / L}%`, top: `${100 * b.y / H}%`, width: `${100 * b.l / L}%`, height: `${100 * b.h / H}%` });
}

function peindreRetouche() {   // seulement quand l'image tourne : le cadre et les zones sont posés par-dessus
  const { vue } = imageRetouche, toile = $("#image-retouche"), penche = retouche.tours % 2;
  toile.width = penche ? vue.naturalHeight : vue.naturalWidth;
  toile.height = penche ? vue.naturalWidth : vue.naturalHeight;
  const c = toile.getContext("2d");
  c.translate(toile.width / 2, toile.height / 2);
  c.rotate(retouche.tours * Math.PI / 2);
  c.scale(retouche.miroir ? -1 : 1, 1);
  c.drawImage(vue, -vue.naturalWidth / 2, -vue.naturalHeight / 2);
}

function zoneRetouche(i) {
  const el = document.createElement("div"), croix = $("#row-detour").content.querySelector(".rm").cloneNode(true), coin = document.createElement("i");
  el.tabIndex = 0;
  el.setAttribute("role", "group");
  el.setAttribute("aria-label", `Zone cachée ${i + 1}. Flèches pour la déplacer, Maj et flèches pour changer sa taille, Suppr pour la retirer.`);
  coin.dataset.prise = "se";
  croix.className = "";
  croix.onclick = () => retirerZone(i);
  el.append(coin, croix);
  return el;
}

function dessinerRetouche() {
  const { cadre, zones, ratio, largeur } = retouche, { cache, largeur: champ } = formRetouche.elements, bloc = $("#zones-retouche");
  while (bloc.children.length > zones.length) bloc.lastElementChild.remove();
  while (bloc.children.length < zones.length) bloc.append(zoneRetouche(bloc.children.length));
  zones.forEach((z, i) => { placerRetouche(bloc.children[i], z); bloc.children[i].className = `zone-retouche${cache.value === "flou" ? " flou" : ""}`; });
  placerRetouche(cadreRetouche, cadre);
  placerRetouche($("#ombre-retouche"), cadre);
  cadreRetouche.classList.toggle("fixe", Boolean(ratio));
  const l = largeur || cadre.l;
  if (champ !== document.activeElement) champ.value = l;
  $("#taille-retouche").textContent = `${imageRetouche.nom}, ${imageRetouche.l} × ${imageRetouche.h} vers ${l} × ${Math.max(1, Math.round(cadre.h * l / cadre.l))}`;
  $("#annuler-retouche").disabled = !passeRetouche.length;
}

// Toute modification passe par ici : elle peut être annulée, et la copie déjà faite ne lui correspond plus.
function changerRetouche(changement) {
  passeRetouche.push(retouche);
  suivreRetouche(changement);
}
function suivreRetouche(changement) {   // la suite d'un même geste : un seul « Annuler » le défait
  retouche = { ...retouche, ...changement };
  copieRetouche.vider();
  if ("tours" in changement) peindreRetouche();
  dessinerRetouche();
}

function pivoter(sens) {   // 1 : à droite, -1 : à gauche, 0 : miroir
  let [L, H] = tailleRetouche(), { cadre, zones, tours, miroir, ratio } = retouche;
  const partout = (f) => { cadre = f(cadre); zones = zones.map(f); };
  if (sens) {
    for (let i = 0; i < (sens + 4) % 4; i++) { const [l, h] = [L, H]; partout((b) => tourner(b, l, h)); [L, H] = [H, L]; }
    tours = (tours + sens + 4) % 4;
    if (ratio) cadre = plusGrand(ratio, L, H);   // un 16:9 couché reste couché
  } else {   // le miroir s'applique avant la rotation : vu après elle, il en change le sens
    partout((b) => retourner(b, L));
    tours = (4 - tours) % 4;
    miroir = !miroir;
  }
  changerRetouche({ cadre, zones, tours, miroir });
}

function retirerZone(i) { changerRetouche({ zones: retouche.zones.filter((_, j) => j !== i) }); cadreRetouche.focus(); }
const remplacerZone = (i, b) => ({ zones: retouche.zones.map((z, j) => (j === i ? b : z)) });
function modeDessin(oui) {
  $("#dessiner-retouche").setAttribute("aria-pressed", oui);
  sceneRetouche.classList.toggle("dessine", oui);
}

// --- souris et clavier ------------------------------------------------------------------------------------------
const quelleZone = (el) => [...$("#zones-retouche").children].indexOf(el.closest(".zone-retouche"));

sceneRetouche.onpointerdown = (e) => {
  if (e.button || e.target.closest("button")) return;
  const dessin = sceneRetouche.classList.contains("dessine"), zone = quelleZone(e.target), prise = e.target.dataset.prise || "";
  if (!dessin && zone < 0 && !e.target.closest("#cadre-retouche")) return;
  const vue = sceneRetouche.getBoundingClientRect(), [L, H] = tailleRetouche(), part = L / vue.width;
  gesteRetouche = { x: e.clientX, y: e.clientY, part, zone, prise, bouge: false, depart: zone >= 0 ? retouche.zones[zone] : retouche.cadre };
  if (dessin) Object.assign(gesteRetouche, { zone: retouche.zones.length, dessin: true,
    depart: { x: Math.round(borner((e.clientX - vue.left) * part, 0, L - 1)), y: Math.round(borner((e.clientY - vue.top) * part, 0, H - 1)), l: 1, h: 1 } });
  sceneRetouche.setPointerCapture(e.pointerId);
};
sceneRetouche.onpointermove = (e) => {
  const g = gesteRetouche;
  if (!g) return;
  const [L, H] = tailleRetouche(), dx = (e.clientX - g.x) * g.part, dy = (e.clientY - g.y) * g.part;
  if (!g.bouge && Math.hypot(e.clientX - g.x, e.clientY - g.y) < 3) return;   // un simple clic ne change rien
  if (!g.bouge) passeRetouche.push(retouche);
  g.bouge = true;
  const prise = g.dessin ? `${dy < 0 ? "n" : "s"}${dx < 0 ? "o" : "e"}` : g.prise;
  const b = prise ? etirer(g.depart, prise, dx, dy, L, H, g.zone < 0 && retouche.ratio) : deplacer(g.depart, dx, dy, L, H);
  suivreRetouche(g.zone < 0 ? { cadre: b } : g.zone === retouche.zones.length ? { zones: [...retouche.zones, b] } : remplacerZone(g.zone, b));
};
sceneRetouche.onpointerup = sceneRetouche.onpointercancel = () => { gesteRetouche = null; };

sceneRetouche.onkeydown = (e) => {
  const zone = quelleZone(e.target), [L, H] = tailleRetouche(), pas = Math.max(1, Math.round(Math.max(L, H) / 100));
  if (zone < 0 && e.target !== cadreRetouche) return;
  if (zone >= 0 && ["Delete", "Backspace"].includes(e.key)) { e.preventDefault(); return retirerZone(zone); }
  const [dx, dy] = { ArrowLeft: [-pas, 0], ArrowRight: [pas, 0], ArrowUp: [0, -pas], ArrowDown: [0, pas] }[e.key] || [];
  if (dx === undefined) return;
  e.preventDefault();
  const depart = zone < 0 ? retouche.cadre : retouche.zones[zone], ratio = zone < 0 && retouche.ratio;
  // proportions fixes : la largeur mène, sinon rétrécir la hauteur seule ne changerait rien
  const b = !e.shiftKey ? deplacer(depart, dx, dy, L, H) : etirer(depart, ratio ? "se" : dx ? "e" : "s", ratio ? dx + dy * ratio : dx, ratio ? dx / ratio + dy : dy, L, H, ratio);
  changerRetouche(zone < 0 ? { cadre: b } : remplacerZone(zone, b));
};

// --- fichier et actions -----------------------------------------------------------------------------------------
async function ouvrirRetouche(file) {
  const essai = essaiRetouche = {}, fd = new FormData(), note = $("#etat-retouche");
  fd.append("file", file);
  copieRetouche.vider();
  oublier(imageRetouche?.id);
  imageRetouche = null;
  formRetouche.hidden = true;
  note.classList.remove("error");
  note.textContent = "Ouverture…";
  try {
    const recu = await api("/api/retoucher/ajouter", { method: "POST", body: fd });
    if (essaiRetouche !== essai) return oublier(recu.id);   // une autre image est arrivée entre-temps
    imageRetouche = { id: recu.id, nom: file.name, l: recu.largeur, h: recu.hauteur, vue: Object.assign(new Image(), { src: `/api/retoucher/vue/${recu.id}` }) };
    await imageRetouche.vue.decode();
    if (essaiRetouche !== essai) return;
    passeRetouche = [];
    formRetouche.reset();
    formRetouche.elements.format.value = recu.format;
    modeDessin(false);
    note.textContent = "";
    formRetouche.hidden = false;
    retouche = { tours: 0, miroir: false, ratio: 0, cadre: { x: 0, y: 0, l: recu.largeur, h: recu.hauteur }, zones: [], largeur: null };
    peindreRetouche();
    dessinerRetouche();
  } catch (e) {
    if (essaiRetouche !== essai) return;
    note.classList.add("error");
    note.textContent = e.message;
  }
}

$("#picker-retoucher").onchange = (e) => { if (e.target.files[0]) ouvrirRetouche(e.target.files[0]); e.target.value = ""; };
$("#gauche-retouche").onclick = () => pivoter(-1);
$("#droite-retouche").onclick = () => pivoter(1);
$("#miroir-retouche").onclick = () => pivoter(0);
$("#annuler-retouche").onclick = () => {
  suivreRetouche({ ...passeRetouche.pop() });
  formRetouche.elements.ratio.value = String(retouche.ratio);   // une valeur vide serait ignorée par Chrome
};
$("#dessiner-retouche").onclick = (e) => {
  if (e.detail) return modeDessin(!sceneRetouche.classList.contains("dessine"));
  const [L, H] = tailleRetouche(), { cadre } = retouche;   // au clavier : une zone au milieu du cadre, à placer avec les flèches
  changerRetouche({ zones: [...retouche.zones, deplacer({ x: 0, y: 0, l: Math.ceil(cadre.l / 3), h: Math.ceil(cadre.h / 8) }, cadre.x + cadre.l / 3, cadre.y + cadre.h * 7 / 16, L, H)] });
  $("#zones-retouche").lastElementChild.focus();
};
formRetouche.onchange = ({ target }) => {
  if (target.name === "ratio") {
    const ratio = Number(target.value);
    changerRetouche({ ratio, ...(ratio && { cadre: plusGrand(ratio, ...tailleRetouche()) }) });
  } else if (target.name === "largeur") changerRetouche({ largeur: Math.round(Number(target.value)) || null });
  else suivreRetouche({});   // noir ou flou, format : seule la copie déjà faite ne vaut plus
};
formRetouche.onsubmit = (e) => {
  e.preventDefault();
  const { tours, miroir, cadre, zones, largeur } = retouche, liste = (b) => [b.x, b.y, b.l, b.h], { cache, format } = formRetouche.elements;
  copieRetouche.lancer("/api/retoucher/creer", { id: imageRetouche.id, tours, miroir, cadre: liste(cadre), zones: zones.map(liste), flou: cache.value === "flou",
    largeur: largeur || cadre.l, format: format.value });
};
addEventListener("pagehide", (e) => { if (!e.persisted) oublier(imageRetouche?.id); });
