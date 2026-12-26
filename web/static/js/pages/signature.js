// Signer une page (page PDF) : la page en grand, la signature dessinée ou importée, posée à la souris. La grille n'en garde
// qu'un réglage, { image, x, y, l, h, tour, vue } : x, y, l et h en parts de la page telle qu'elle était affichée (tournée de tour),
// vue : sa vignette signée. Le serveur la pose à la création du PDF.
const dessinSignature = $("#dessin-signature"), poseSignature = $("#pose-signature"), feuilleSignature = $("#page-signature"), garderSignature = $("#garder-signature");
let signature = null;         // { image, ratio } : adresse du PNG rogné, et sa largeur sur sa hauteur
let placeSignature = { x: .55, y: .75, l: .36 };   // { x, y, l } sur la page ; la hauteur suit
let importee = false, trait = null, prisSignature = null, signatureLue = false;

const pageEnCours = () => pagesPdf.find((p) => p.el === pageSignee);
const hauteurSignature = () => placeSignature.l * feuilleSignature.naturalWidth / feuilleSignature.naturalHeight / signature.ratio;
function chargerImage(adresse) {
  const img = new Image();
  img.src = adresse;
  return img.decode().then(() => img);
}

function placerSignature({ x, y, l } = placeSignature) {   // toujours entière dans la page
  placeSignature = { x, y, l };
  poseSignature.hidden = $("#poser-signature").disabled = !signature;
  $("#retirer-signature").hidden = !pageEnCours()?.signature;
  if (!signature) return;
  if (hauteurSignature() > 1) placeSignature.l /= hauteurSignature();
  const h = hauteurSignature(), dans = (v, max) => Math.max(0, Math.min(v, max));
  Object.assign(placeSignature, { x: dans(x, 1 - placeSignature.l), y: dans(y, 1 - h) });
  Object.assign(poseSignature.style, { left: `${placeSignature.x * 100}%`, top: `${placeSignature.y * 100}%`, width: `${placeSignature.l * 100}%`, height: `${h * 100}%` });
  $("#taille-signature").value = placeSignature.l * 100;
}

function dimensionner(l) {   // grandit ou rétrécit autour de son milieu
  if (!signature) return placerSignature({ ...placeSignature, l });
  const { x, y, l: avant } = placeSignature, h = hauteurSignature();
  placerSignature({ x: x + (avant - l) / 2, y: y + h * (1 - l / avant) / 2, l });
}

// --- la page à signer -------------------------------------------------------------------------------------------
async function ouvrirSignature(p) {
  pageSignee = p.el;
  $("#pages-pdf").hidden = true;
  $("#signature-pdf").hidden = false;
  $("#nom-signature").textContent = `${p.source.nom}, page ${p.rang + 1}`;
  poseSignature.hidden = true;
  $("#poser-signature").disabled = true;
  etatSignature("");
  $("#retour-signature").focus();
  try {
    if (!signatureLue) {
      const { image } = await api("/api/signature");
      signatureLue = true;
      if (image && !signature) { await prendreSignature(image); garderSignature.checked = true; }
    }
    feuilleSignature.src = `${adressePdf(p)}?grand=1&tour=${p.tour}`;
    await feuilleSignature.decode();
    if (pageSignee !== p.el) return;
    const deja = p.signature;
    if (deja) await prendreSignature(deja.image);
    placerSignature(deja && deja.tour === p.tour ? deja : placeSignature);
  } catch (e) { if (pageSignee === p.el) etatSignature(e.message, true); }
}
function fermerSignature() {
  pageSignee = null;
  $("#signature-pdf").hidden = true;
  $("#pages-pdf").hidden = false;
  $("#signer-pdf").focus();
}
function etatSignature(texte, erreur = false) {
  $("#etat-signature").textContent = texte;
  $("#etat-signature").classList.toggle("error", erreur);
}

// La vignette de la grille, signée : elle garde l'orientation d'origine de la page, la grille la tourne.
async function vignetteSignee({ image, x, y, l, h, tour }) {
  const toile = document.createElement("canvas"), c = toile.getContext("2d"), { naturalWidth: L, naturalHeight: H } = feuilleSignature, part = 360 / Math.max(L, H);
  [toile.width, toile.height] = (tour % 180 ? [H, L] : [L, H]).map((n) => Math.round(n * part));
  c.translate(toile.width / 2, toile.height / 2);
  c.rotate(-tour * Math.PI / 180);
  c.scale(part, part);
  c.translate(-L / 2, -H / 2);
  c.drawImage(feuilleSignature, 0, 0);
  c.drawImage(await chargerImage(image), x * L, y * H, l * L, h * H);
  return toile.toDataURL("image/webp", .85);
}

$("#signer-pdf").onclick = () => ouvrirSignature(pagesPdf.find((p) => p.choisie) || pagesPdf.at(-1));   // aucune choisie : la dernière, où l'on signe d'ordinaire
$("#retour-signature").onclick = fermerSignature;
$("#retirer-signature").onclick = () => { const p = pageEnCours(); changerPdf(() => { p.signature = null; }); fermerSignature(); };
$("#poser-signature").onclick = async () => {
  const p = pageEnCours(), posee = { ...placeSignature, h: hauteurSignature(), image: signature.image, tour: p.tour };
  posee.vue = await vignetteSignee(posee);
  if (pageEnCours() !== p) return;   // fichier retiré entre-temps
  changerPdf(() => { p.signature = posee; });
  if (garderSignature.checked) enregistrerSignature();
  fermerSignature();
};

// --- la signature -----------------------------------------------------------------------------------------------
async function prendreSignature(image) {   // une image toute faite : montrée dans le cadre de dessin
  const img = await chargerImage(image), c = dessinSignature.getContext("2d"), { width: L, height: H } = dessinSignature;
  const part = Math.min(L * .9 / img.naturalWidth, H * .9 / img.naturalHeight), [l, h] = [img.naturalWidth * part, img.naturalHeight * part];
  c.clearRect(0, 0, L, H);
  c.drawImage(img, (L - l) / 2, (H - h) / 2, l, h);
  signature = { image, ratio: img.naturalWidth / img.naturalHeight };
  importee = true;
  poseSignature.querySelector("img").src = image;
}

function viderSignature() {
  dessinSignature.getContext("2d").clearRect(0, 0, dessinSignature.width, dessinSignature.height);
  signature = null;
  importee = false;
  etatSignature("");
  placerSignature();
}

function releverDessin() {   // rogne le dessin à l'encre
  const { width: L, height: H } = dessinSignature, { data } = dessinSignature.getContext("2d").getImageData(0, 0, L, H);
  let [g, d, h, b] = [L, -1, H, -1];
  for (let y = 0; y < H; y++) for (let x = 0; x < L; x++) if (data[(y * L + x) * 4 + 3]) { g = Math.min(g, x); d = Math.max(d, x); h = Math.min(h, y); b = Math.max(b, y); }
  if (d < 0) return;
  const toile = document.createElement("canvas");
  Object.assign(toile, { width: d - g + 1, height: b - h + 1 });
  toile.getContext("2d").drawImage(dessinSignature, -g, -h);
  signature = { image: toile.toDataURL("image/png"), ratio: toile.width / toile.height };
  poseSignature.querySelector("img").src = signature.image;
  placerSignature();
}

const pointDessin = (e) => { const r = dessinSignature.getBoundingClientRect(); return [(e.clientX - r.left) * dessinSignature.width / r.width, (e.clientY - r.top) * dessinSignature.height / r.height]; };
dessinSignature.onpointerdown = (e) => {
  if (e.button) return;
  if (importee) viderSignature();   // on ne dessine pas par-dessus une photo
  dessinSignature.setPointerCapture(e.pointerId);
  trait = pointDessin(e);
  tracer(trait);
};
function tracer(vers) {
  const c = dessinSignature.getContext("2d");
  Object.assign(c, { lineWidth: 9, lineCap: "round", lineJoin: "round", strokeStyle: "#14203c" });
  c.beginPath();
  c.moveTo(...trait);
  c.lineTo(...vers);
  c.stroke();
  trait = vers;
}
dessinSignature.onpointermove = (e) => { if (trait) (e.getCoalescedEvents?.() || [e]).forEach((p) => tracer(pointDessin(p))); };
dessinSignature.onpointerup = dessinSignature.onpointercancel = () => { if (trait) { trait = null; releverDessin(); } };
$("#effacer-signature").onclick = viderSignature;

$("#picker-signature").onchange = async (e) => {
  const file = e.target.files[0], fd = new FormData();
  e.target.value = "";
  if (!file) return;
  fd.append("file", file);
  etatSignature("Lecture…");
  try {
    await prendreSignature((await api("/api/signature/photo", { method: "POST", body: fd })).image);
    etatSignature("");
    placerSignature();
  } catch (err) { etatSignature(err.message, true); }
};

const enregistrerSignature = () => api("/api/signature", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ image: signature.image }) }).catch((e) => prevenir(e.message));
garderSignature.onchange = () => {   // sans signature encore : elle sera gardée une fois posée
  if (!garderSignature.checked) fetch("/api/signature", { method: "DELETE" }).then((r) => { if (!r.ok) throw r; }).catch(() => { garderSignature.checked = true; prevenir("La signature n'a pas pu être effacée de ce PC."); });
  else if (signature) enregistrerSignature();
};

// --- la déplacer ------------------------------------------------------------------------------------------------
poseSignature.onpointerdown = (e) => {
  if (e.button) return;
  prisSignature = { x: e.clientX, y: e.clientY, depart: placeSignature };
  poseSignature.setPointerCapture(e.pointerId);
};
poseSignature.onpointermove = (e) => {
  if (!prisSignature) return;
  const { width, height } = $("#scene-signature").getBoundingClientRect(), { x, y, depart } = prisSignature;
  placerSignature({ x: depart.x + (e.clientX - x) / width, y: depart.y + (e.clientY - y) / height, l: depart.l });
};
poseSignature.onpointerup = poseSignature.onpointercancel = () => { prisSignature = null; };
poseSignature.onkeydown = (e) => {
  const [dx, dy] = { ArrowLeft: [-.01, 0], ArrowRight: [.01, 0], ArrowUp: [0, -.01], ArrowDown: [0, .01] }[e.key] || [], pas = { "+": .02, "=": .02, "-": -.02 }[e.key];
  if (dx === undefined && !pas) return;
  e.preventDefault();
  if (pas) dimensionner(Math.max(.05, Math.min(.8, placeSignature.l + pas)));
  else placerSignature({ ...placeSignature, x: placeSignature.x + dx, y: placeSignature.y + dy });
};
$("#taille-signature").oninput = (e) => dimensionner(e.target.value / 100);
