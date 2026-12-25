// Page Texte : un fichier à la fois. Déposé, il est lu par Windows ; le texte se corrige ici, page par page, et rien
// n'est créé avant « Créer le fichier ».
const ficheTexte = { id: null, lu: null, corrige: false };
const creationTexte = creation($("#creation-texte"), "Fily : texte prêt");
const lectureTexte = creation($("#lecture-texte"), "Fily : texte lu", { verbe: "Lecture", fini: montrerTexte });
let languesTexte = null;

const zonesTexte = () => [...document.querySelectorAll("#pages-texte textarea")];
function noteTexte(message, erreur = false) { $("#note-texte").textContent = message; $("#tete-texte").classList.toggle("error", erreur); }

function chargerLangues() {
  return languesTexte ??= api("/api/texte/langues").then((langues) => {
    if (!langues.length) throw new Error("Windows n'a aucune langue de lecture sur ce PC. Ajoutez-en une dans Paramètres de Windows, Heure et langue, Langue et région, puis déposez à nouveau le fichier.");
    $("#langue-texte").replaceChildren(...langues.map((l) => new Option(l.nom, l.code)));
    const mienne = langues.find((l) => l.code.slice(0, 2) === navigator.language.slice(0, 2));
    if (mienne) $("#langue-texte").value = mienne.code;
  }).catch((e) => { languesTexte = null; throw e; });
}

function viderTexte() {
  creationTexte.vider();
  lectureTexte.vider();
  ficheTexte.lu = null;
  ficheTexte.corrige = false;
  $("#pages-texte").textContent = "";
  $("#travail-texte").hidden = true;
}

async function ouvrirTexte(file) {
  if (ficheTexte.corrige && !confirm("Vos corrections seront perdues. Ouvrir quand même un autre fichier ?")) return;
  viderTexte();
  oublier(ficheTexte.id);
  ficheTexte.id = null;
  const essai = ficheTexte.essai = {}, fd = new FormData();
  fd.append("file", file);
  $("#tete-texte").hidden = false;
  $("#nom-texte").textContent = file.name;
  noteTexte("Ouverture…");
  try {
    await chargerLangues();
    const r = await fetch("/api/pdf/ajouter", { method: "POST", body: fd }).catch(() => null), recu = await r?.json().catch(() => null);
    if (ficheTexte.essai !== essai) return oublier(recu?.id);   // un autre fichier est arrivé entre-temps
    if (recu?.protege) throw new Error("Ce PDF a un mot de passe. Ouvrez-le d'abord dans la page PDF pour en créer une copie sans protection.");
    if (!r?.ok || !recu) throw new Error(recu?.error || "Fily ne répond pas.");
    ficheTexte.id = recu.id;
    noteTexte(`${recu.pages.length} page${recu.pages.length > 1 ? "s" : ""}`);
    lireTexte();
  } catch (e) { if (ficheTexte.essai === essai) noteTexte(e.message, true); }
}

function lireTexte() {
  viderTexte();
  lectureTexte.lancer("/api/texte/lire", { id: ficheTexte.id, langue: $("#langue-texte").value });
}

async function montrerTexte(lu) {
  const pages = await api(`/api/texte/lu/${lu}`);
  ficheTexte.lu = lu;
  $("#pages-texte").replaceChildren(...pages.map(({ texte, deja }, rang) => {
    const bloc = document.createElement("div"), titre = document.createElement("h2"), note = document.createElement("p"), zone = document.createElement("textarea");
    bloc.className = "panel page-lue";
    titre.textContent = `Page ${rang + 1}`;
    titre.hidden = pages.length === 1;
    note.textContent = deja ? "Cette page avait déjà son texte. Vos corrections iront dans le Word et le Texte, pas dans le PDF." : texte ? "" : "Aucun texte trouvé sur cette page.";
    note.hidden = !note.textContent;
    Object.assign(zone, { value: texte, spellcheck: true, oninput: () => { ficheTexte.corrige = true; creationTexte.vider(); } });
    zone.setAttribute("aria-label", `Texte de la page ${rang + 1}`);
    bloc.append(titre, note, Object.assign(new Image(), { loading: "lazy", alt: `Page ${rang + 1} du fichier`, src: `/api/pdf/vignette/${ficheTexte.id}/${rang}?grand=1` }), zone);
    return bloc;
  }));
  $("#travail-texte").hidden = false;
}

let langueLue = null;
$("#langue-texte").onfocus = (e) => { langueLue = e.target.value; };
$("#langue-texte").onchange = (e) => {
  if (!ficheTexte.id) return;
  if (ficheTexte.corrige && !confirm("Vos corrections seront perdues. Relire dans cette langue ?")) { e.target.value = langueLue; return; }
  langueLue = e.target.value;
  lireTexte();
};
$("#picker-texte").onchange = (e) => { if (e.target.files[0]) ouvrirTexte(e.target.files[0]); e.target.value = ""; };
$("#copier-texte").onclick = async (e) => {
  const bouton = e.currentTarget;
  const copie = await navigator.clipboard.writeText(zonesTexte().map((z) => z.value.trim()).filter(Boolean).join("\n\n")).then(() => true, () => false);
  bouton.textContent = copie ? "Texte copié" : "Copie refusée par le navigateur";
  setTimeout(() => { bouton.textContent = "Copier le texte"; }, 2000);
};
$("#format-texte").onchange = () => creationTexte.vider();
$("#creer-texte").onsubmit = (e) => {
  e.preventDefault();
  creationTexte.lancer("/api/texte/creer", { id: ficheTexte.id, lu: ficheTexte.lu, textes: zonesTexte().map((z) => z.value), format: $("#format-texte").value });
};
addEventListener("pagehide", (e) => { if (!e.persisted) { lectureTexte.vider(); creationTexte.vider(); oublier(ficheTexte.id); } });
