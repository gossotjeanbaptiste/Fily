// Pistes d'une vidéo : envoyée dès le dépôt, le serveur lit ses pistes (vidéo, audio, sous-titres) ; un panneau
// sous la ligne permet de les choisir, la meilleure qualité est signalée. Sans choix, le serveur prend ses défauts.
const LANGUES = { fre: "Français", fra: "Français", eng: "Anglais", ger: "Allemand", deu: "Allemand", spa: "Espagnol",
  ita: "Italien", por: "Portugais", jpn: "Japonais", chi: "Chinois", zho: "Chinois", kor: "Coréen", rus: "Russe",
  ara: "Arabe", dut: "Néerlandais", nld: "Néerlandais", pol: "Polonais", swe: "Suédois", nor: "Norvégien",
  dan: "Danois", fin: "Finnois", tur: "Turc", hin: "Hindi", gre: "Grec", ell: "Grec", heb: "Hébreu", cze: "Tchèque",
  ces: "Tchèque", hun: "Hongrois", ukr: "Ukrainien", tha: "Thaï", vie: "Vietnamien" };
const CANAUX = { 1: "mono", 2: "stéréo", 3: "2.1", 6: "5.1", 7: "6.1", 8: "7.1" };
let fileReception = Promise.resolve();   // une vidéo reçue à la fois : la copie locale reste rapide

function langue(p) {
  return p.langue ? LANGUES[p.langue] || p.langue.toUpperCase() : "Langue inconnue";
}

function decrirePiste(p) {
  const codec = p.codec.replace(/_subtitle$/, "").replace("hdmv_pgs", "PGS").replace("dvd", "VobSub").toUpperCase();
  if (p.genre === "video") return [`${p.largeur}×${p.hauteur}`, p.ips && `${+p.ips.toFixed(2)} i/s`, codec, p.debit && `${p.debit} kb/s`];
  if (p.genre === "audio") return [langue(p), CANAUX[p.canaux] || `${p.canaux} canaux`, p.debit && `${p.debit} kb/s`, codec];
  return [langue(p), p.image ? "dessiné" : "en texte", p.forcee && "forcé"];
}

// Après la détection : une vidéo locale part tout de suite vers le serveur, qui lit ses pistes.
function recevoirPistes(it) {
  if (limite && it.file.size > limite) return;   // refusée à l'envoi, avec le message de la limite
  it.reception = true;
  setState(it, "uploading", "Lecture des pistes…", 0);
  fileReception = fileReception.then(() => new Promise((fini) => {
    const fd = new FormData();
    fd.append("file", it.file);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/recevoir");
    xhr.upload.onprogress = (e) => e.lengthComputable && items.includes(it) && setState(it, "uploading", "Lecture des pistes…", e.loaded / e.total);
    xhr.onloadend = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch { /* réponse vide */ }
      it.reception = false;
      if (!items.includes(it)) { oublier(data.id); return fini(); }   // retirée pendant l'envoi
      if (xhr.status === 200) pistesRecues(it, data);   // sinon : conversion classique, fichier envoyé au moment voulu
      setState(it, "idle", "En attente");
      suivreCommun(it);   // format commun choisi pendant la lecture
      if (it.aLancer) { it.aLancer = false; start(it); }
      fini();
    };
    xhr.send(fd);
  }));
}

function pistesRecues(it, data) {
  it.recu = data.id;
  it.pistes = data;
  it.choix = null;
  const n = (g) => data.pistes.filter((p) => p.genre === g).length;
  const video = data.pistes.find((p) => p.index === data.meilleure.video);
  it.resume = [video && `${video.hauteur}p`, n("audio") > 1 && `${n("audio")} audios`,
    n("sous_titre") && `${n("sous_titre")} sous-titre${n("sous_titre") > 1 ? "s" : ""}`].filter(Boolean).join(", ");
  it.el.querySelector(".meta").textContent = [fmtSize(it.file.size), it.note, it.resume].filter(Boolean).join(", ");
  const bouton = it.el.querySelector(".pistes-btn");
  bouton.hidden = !(n("video") > 1 || n("audio") > 1 || n("sous_titre"));   // rien à choisir sinon
  bouton.onclick = () => {
    const panneau = it.el.querySelector(".panneau-pistes");
    const ouvrir = !panneau.ouvert;
    if (ouvrir) dessinerPistes(it);
    deplier(panneau, ouvrir);
    bouton.setAttribute("aria-expanded", String(ouvrir));
  };
}

// Le panneau descend en ralentissant (ease-out) et remonte en accélérant (ease-in) ; un clic en plein mouvement
// le renvoie dans l'autre sens depuis là où il en est.
function deplier(panneau, ouvrir) {
  panneau.ouvert = ouvrir;
  if (panneau.anim?.playState === "running") { panneau.anim.reverse(); return; }
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) { panneau.hidden = !ouvrir; return; }
  panneau.hidden = false;
  const style = getComputedStyle(panneau);
  const plein = { height: `${panneau.offsetHeight}px`, paddingTop: style.paddingTop, paddingBottom: style.paddingBottom,
    marginTop: "0px", opacity: 1 };
  const replie = { height: "0px", paddingTop: "0px", paddingBottom: "0px", marginTop: "-16px", opacity: 0 };   // -16px : l'écart de la grille de la ligne
  panneau.anim = panneau.animate(ouvrir ? [replie, plein] : [plein, replie], ouvrir
    ? { duration: 320, easing: "cubic-bezier(.22, 1, .36, 1)" }
    : { duration: 220, easing: "cubic-bezier(.55, 0, 1, .45)" });
  panneau.anim.onfinish = () => { panneau.hidden = !panneau.ouvert; };
}

// Choix courant pour la sortie choisie (le défaut du serveur tant qu'on n'a rien touché).
function choixCourant(it) {
  const c = it.pistes.cibles[it.target];
  return it.choix || structuredClone(c.defaut);
}

function dessinerPistes(it) {
  const panneau = it.el.querySelector(".panneau-pistes");
  const c = it.pistes.cibles[it.target];
  if (!c) { panneau.innerHTML = '<p class="note-pistes">Ce format de sortie ne garde pas de pistes à choisir.</p>'; return; }
  const choix = choixCourant(it), { possible } = c, liste = it.pistes.pistes, ext = it.target.toUpperCase();
  const badge = (p) => (p.index === it.pistes.meilleure[p.genre] ? '<span class="meilleure">Meilleure qualité</span>' : "");
  const ligne = (p, type, nom, coche, desactive, note) => `
    <label class="choix-piste${desactive ? " off" : ""}"><input type="${type}" name="${nom}" value="${p.index}"${coche ? " checked" : ""}${desactive ? " disabled" : ""}>
      <span class="piste-texte">${decrirePiste(p).filter(Boolean).map(echapper).join(", ")}${p.titre ? ` <i>${echapper(p.titre)}</i>` : ""}${p.defaut && p.genre === "audio" ? ' <span class="tag">par défaut</span>' : ""} ${badge(p)}</span>
      ${note ? `<span class="note-pistes">${note}</span>` : ""}</label>`;
  const groupe = (titre, contenu, note, classe = "") => `<fieldset class="${classe}"><legend>${titre}</legend>${note ? `<p class="note-pistes">${note}</p>` : ""}${contenu}</fieldset>`;
  const parGenre = (g) => liste.filter((p) => p.genre === g);
  const nom = `pistes-${items.indexOf(it)}`;
  let html = "";
  if (possible.video && parGenre("video").length > 1) {
    html += groupe("Vidéo", parGenre("video").map((p) => ligne(p, "radio", `${nom}-v`, p.index === choix.video)).join(""));
  }
  if (parGenre("audio").length) {
    const une = possible.audio_max === 1;
    html += groupe(une ? "Audio (une piste)" : "Audio", possible.audio_max === 0 ? "" :
      parGenre("audio").map((p) => ligne(p, une ? "radio" : "checkbox", `${nom}-a`, choix.audio.includes(p.index))).join(""),
      possible.audio_max === 0 ? "Le GIF n'a pas de son." : une ? "" : "La première piste cochée sera lue par défaut.");
  }
  if (parGenre("sous_titre").length && possible.video) {
    const options = ['<option value="">Aucun</option>', ...possible.incruster.map((i) => {
      const p = liste.find((x) => x.index === i);
      return `<option value="${i}"${choix.incruster === i ? " selected" : ""}>${echapper(langue(p))}${p.titre ? ` (${echapper(p.titre)})` : ""}</option>`;
    })].join("");
    html += groupe("Sous-titres", parGenre("sous_titre").map((p) => ligne(p, "checkbox", `${nom}-s`,
      choix.sous_titres.includes(p.index), !possible.sous_titres.includes(p.index),
      possible.sous_titres.includes(p.index) ? "" : p.image ? "dessiné : gardé seulement en MKV" : `pas de piste de sous-titres en ${ext}`)).join("") +
      `<label class="incruster">Incruster dans l'image <select>${options}</select></label>`,
      "Gardés en pistes, ils s'activent dans le lecteur. Incrusté, un sous-titre fait partie de l'image et se voit partout.", "large");
  }
  panneau.innerHTML = html;
  panneau.onchange = () => {
    const coches = (n) => [...panneau.querySelectorAll(`input[name="${n}"]:checked`)].map((x) => +x.value);
    const ordre = (anciens, nouveaux) => [...anciens.filter((i) => nouveaux.includes(i)), ...nouveaux.filter((i) => !anciens.includes(i))];
    const v = coches(`${nom}-v`), choisi = panneau.querySelector(".incruster select")?.value;
    it.choix = { video: v.length ? v[0] : choix.video, audio: ordre(choix.audio, coches(`${nom}-a`)),
      sous_titres: coches(`${nom}-s`).filter((i) => i !== +choisi), incruster: choisi ? +choisi : null };   // incrusté : pas aussi en piste
    if (it.state !== "idle") reset(it);
    dessinerPistes(it);
  };
}

function echapper(t) {
  return String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
}
