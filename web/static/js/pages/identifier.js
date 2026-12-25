// Page Identifier : vrai format des fichiers déposés, lu dans leur contenu par /api/detect (début et fin seulement), et
// infos cachées des photos et des PDF, lues sur le fichier entier par /api/infos.
const AVEC_INFOS = ["jpg", "jpeg", "png", "webp", "heic", "heif", "avif", "pdf"];
function verdict(t) {
  if (!t.ext) return { titre: "Format non reconnu par Fily.", detail: "" };
  const ext = t.ext.toUpperCase();
  const titre = !t.mismatch ? `C'est bien un ${ext}.`
    : t.declared ? `C'est un ${ext}, nommé .${t.declared}.` : `C'est un ${ext}, sans extension.`;
  const cibles = t.targets.filter((x) => x !== t.ext && !SYNONYMES.includes(x)).map((x) => x.toUpperCase());
  return { titre, detail: t.error || (cibles.length ? `Peut devenir : ${cibles.join(", ")}` : "") };
}

function compterId() {
  const n = $("#rows-id").children.length;
  $("#count-id").textContent = n;
  $("#list-id").classList.toggle("has-files", n > 0);
  $("#clear-id").disabled = !n;
}

// Les infos trouvées, cochées : ce qui reste coché part, et Fily crée une copie du fichier sans elles.
async function chercherInfos(file, el) {
  const fd = new FormData(), bloc = el.querySelector(".infos"), detail = el.querySelector(".verdict span"), avant = detail.textContent;
  fd.append("file", file);
  const dire = (texte) => { detail.textContent = avant ? `${avant}. ${texte}` : texte; };
  dire("Recherche d'infos cachées…");
  let recu;
  try { recu = await api("/api/infos/ajouter", { method: "POST", body: fd }); } catch (e) { return dire(e.message); }
  if (!el.isConnected) return oublier(recu.id);   // retiré de la liste entre-temps
  if (!recu.infos.length) return dire("Aucune info cachée trouvée.");
  detail.textContent = avant;
  const copie = creation(bloc.querySelector(".creation"), "Fily : copie sans infos cachées"), bouton = bloc.querySelector("button");
  el.fermer = () => { copie.vider(); oublier(recu.id); };
  bloc.querySelector("legend").textContent = recu.infos.length === 1 ? "1 info cachée" : `${recu.infos.length} infos cachées`;
  for (const { cle, nom, valeur } of recu.infos) {   // valeurs venues du fichier : jamais en HTML
    const ligne = Object.assign(document.createElement("label"), { className: "info" });
    ligne.append(Object.assign(document.createElement("input"), { type: "checkbox", value: cle, checked: true }), ...[nom, valeur].map((t) => Object.assign(document.createElement("span"), { textContent: t })));
    bloc.querySelector("fieldset").append(ligne);
  }
  bloc.querySelector("p").textContent = recu.remarque || "Fily crée une copie. Votre fichier d'origine ne change pas.";
  const cases = [...bloc.querySelectorAll("input")];
  const compter = () => {
    const n = cases.filter((c) => c.checked).length;
    bouton.disabled = !n;
    bouton.textContent = n === cases.length ? "Tout retirer" : n ? `Retirer ${n} info${n > 1 ? "s" : ""}` : "Rien à retirer";
  };
  bloc.oninput = () => { copie.vider(); compter(); };
  bloc.onsubmit = (e) => {
    e.preventDefault();
    copie.lancer("/api/infos/retirer", { id: recu.id, garder: cases.filter((c) => !c.checked).map((c) => c.value) });
  };
  compter();
  bloc.hidden = false;
}

function identifier(files) {
  for (const file of files) {
    const el = $("#row-id").content.firstElementChild.cloneNode(true);
    el.querySelector(".name").textContent = file.name;   // nom venu du fichier : jamais en HTML
    el.querySelector(".meta").textContent = fmtSize(file.size);
    el.querySelector(".rm").onclick = () => { el.fermer?.(); el.remove(); compterId(); };
    $("#rows-id").append(el);
    detect(file).then((t) => {
      const v = verdict(t);
      el.dataset.family = t.family || "";
      el.querySelector(".thumb").textContent = (t.ext || "?").slice(0, 4).toUpperCase();
      el.querySelector(".verdict b").textContent = v.titre;
      el.querySelector(".verdict span").textContent = v.detail;
      el.classList.add(!t.ext ? "inconnu" : t.mismatch ? "faux" : "juste");
      if (AVEC_INFOS.includes(t.ext)) chercherInfos(file, el);
    }).catch((e) => {
      el.querySelector(".verdict b").textContent = e.message;
      el.classList.add("inconnu");
    });
  }
  compterId();
}

$("#picker-id").onchange = (e) => { identifier([...e.target.files]); e.target.value = ""; };
const viderId = () => { for (const el of [...$("#rows-id").children]) { el.fermer?.(); el.remove(); } compterId(); };
$("#clear-id").onclick = viderId;
addEventListener("pagehide", (e) => { if (!e.persisted) viderId(); });
