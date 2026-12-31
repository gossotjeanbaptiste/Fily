// Nouvelle version téléchargée : Fily propose de redémarrer pour l'installer. Rien n'est coupé ni perdu sans le dire :
// il attend la fin des travaux, puis que les fichiers convertis soient enregistrés.
const carteMaj = $("#maj"), goMaj = $("#maj-go"), ligneMaj = $("#maj-menu");
const maj = { version: null, travaux: false, garder: false, attend: false, tard: sessionStorage.getItem("fily-maj-tard"), parti: false, erreur: "" };

function dessinerMaj() {
  carteMaj.hidden = !maj.version || maj.tard === maj.version;
  ligneMaj.hidden = !maj.version || !carteMaj.hidden;
  if (!maj.version) return;
  const dire = (texte, bouton) => {
    if ($("#maj-texte").textContent !== texte) $("#maj-texte").textContent = texte;   // relu seulement s'il change
    if (bouton) goMaj.textContent = bouton;
    goMaj.hidden = !bouton;
  };
  $("#maj-titre").textContent = `Fily ${maj.version.replace(/^v/, "")} est prête`;
  $("#maj-tard").hidden = maj.parti;
  if (maj.parti) dire("Fily redémarre…");
  else if (maj.erreur) dire(maj.erreur);
  else if (maj.travaux && maj.attend) dire("C'est noté : Fily redémarrera quand vos fichiers seront finis et enregistrés.");
  else if (maj.travaux) dire("Un travail est en cours. Fily redémarrera quand il sera fini et enregistré.", "Redémarrer après");
  else if (maj.garder && maj.attend) dire("Enregistrez vos fichiers : Fily redémarrera ensuite.", "Redémarrer quand même");
  else if (maj.garder) dire("Des fichiers ne sont pas encore enregistrés, et un redémarrage les efface.", "Redémarrer après");
  else dire("Fily se ferme, s'installe et se rouvre tout seul, en une minute environ.", "Redémarrer pour installer");
}

async function lireMaj() {
  const r = await api("/api/mise-a-jour");
  Object.assign(maj, { version: r.version, travaux: r.travaux || pasEnvoye(), garder: r.a_enregistrer || texteCorrige() });
}

async function redemarrer() {
  maj.parti = true;
  dessinerMaj();
  try { await api("/api/mise-a-jour", { method: "POST" }); } catch (e) { Object.assign(maj, { parti: false, attend: false, erreur: e.message }); }
  dessinerMaj();
}

// Toutes les 3 s quand le message est à l'écran (il suit les travaux), sinon une fois par minute.
async function suivreMaj() {
  try {
    if (!maj.parti) await lireMaj();
    if (maj.attend && !maj.parti && !maj.travaux && !maj.garder) await redemarrer();
  } catch { /* Fily fermé ou occupé : au prochain tour */ }
  dessinerMaj();
  setTimeout(suivreMaj, carteMaj.hidden ? 60000 : 3000);
}

goMaj.onclick = async () => {
  const quandMeme = maj.attend && maj.garder && !maj.travaux;
  await lireMaj().catch(() => {});   // un travail a pu démarrer depuis le dernier tour
  if (!maj.travaux && (quandMeme || !maj.garder)) return redemarrer();
  maj.attend = true;
  dessinerMaj();
};
$("#maj-tard").onclick = () => {
  Object.assign(maj, { attend: false, erreur: "", tard: maj.version });
  sessionStorage.setItem("fily-maj-tard", maj.version);
  dessinerMaj();
};
ligneMaj.onclick = () => { maj.tard = null; sessionStorage.removeItem("fily-maj-tard"); lireMaj().catch(() => {}).finally(dessinerMaj); };
suivreMaj();
