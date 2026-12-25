// Atelier commun aux pages Détourer et Alléger : chaque fichier déposé part tout de suite au serveur. Celle
// choisie dans la liste s'affiche en grand, avant et après superposés ; la séparation se fait glisser sur l'image
// elle-même (un curseur invisible la couvre, qui marche aussi au clavier).
const ateliers = [];

// nom : fin des identifiants de la page (#drop-nom, #liste-nom…). page : ce qui lui est propre.
//   nouvelle() : champs d'une image ajoutée        remplir(fd, it) : ce qu'on demande au serveur
//   travail(job) : [message, part]                 fini(job) : message d'une image terminée
//   refus(t) : pourquoi ce fichier (réponse de /api/detect) n'est pas pris, ou rien
//   apercu(job) : false s'il n'y a rien à comparer (son, document)
//   blanc(it) : fond blanc sous le résultat        montrer(vue, it, occupe, relancable) : reste du panneau
function atelier(nom, page) {
  const images = [];         // { file, el, state, message, part, jobId, job, essai }
  let vue = null;            // image affichée en grand
  let envois = Promise.resolve();   // une image envoyée après l'autre
  const panneau = $(`#${nom}`), comparer = panneau.querySelector(".comparer");

  function ligne(file, champs = page.nouvelle()) {
    const el = $("#row-detour").content.firstElementChild.cloneNode(true);
    const it = { file, el, ...champs };
    el.querySelector(".name").textContent = el.querySelector(".name").title = file.name;   // nom venu du fichier : jamais en HTML
    el.querySelector(".thumb").textContent = (file.name.split(".").pop() || "?").slice(0, 4).toUpperCase();
    el.querySelector(".voir").onclick = () => { vue = it; dessiner(); };
    el.querySelector(".rm").onclick = () => retirer(it);
    images.push(it);
    vue ||= it;
    $(`#rows-${nom}`).append(el);
    return it;
  }

  // Lance ou relance (autre demande, Réessayer). it.essai : un essai remplacé par un plus récent s'arrête de lui-même.
  function lancer(it) {
    const essai = it.essai = {}, actif = () => it.essai === essai;
    oublier(it.jobId);
    it.jobId = null;
    etat(it, "attente", "En attente…");
    envois = envois.then(async () => {
      if (!actif()) return;
      try {
        const t = await detect(it.file);
        const refus = page.refus(t);
        if (refus) throw new Error(refus);
        it.famille = it.el.dataset.family = t.family;
        const fd = new FormData();
        fd.append("file", it.file);
        page.remplir(fd, it);
        if (!actif()) return;
        const { id } = await api("/api/convert", { method: "POST", body: fd });
        if (!actif()) return oublier(id);   // retiré ou relancé pendant l'envoi
        suivre(it, id, Date.now());
      } catch (e) { if (actif()) etat(it, "error", e.message); }
    });
  }

  async function suivre(it, id, debut) {
    it.jobId = id;
    try {
      while (it.jobId === id) {   // retirée ou relancée entre-temps : plus rien à demander
        const job = await api(`/api/job/${id}`);
        if (it.jobId !== id) return;
        if (job.status === "done") { prevenir(page.titre, job.name, debut); return terminer(it, job); }
        if (job.status === "error") throw new Error(job.error);
        etat(it, "working", ...(job.attente ? [placeFile(job.attente)] : page.travail(job)));
        await new Promise((r) => setTimeout(r, 300));
      }
    } catch (e) { if (it.jobId === id) etat(it, "error", e.message); }
  }

  function terminer(it, job) {
    const img = new Image(), thumb = it.el.querySelector(".thumb");
    it.job = job;
    img.alt = "";
    if (page.apercu(job)) {
      img.src = `/api/apercu/${it.jobId}/apres`;
      thumb.replaceChildren(img);
    }
    thumb.classList.toggle("blanc", page.blanc(it));
    etat(it, "done", page.fini(job));
  }

  function retirer(it) {
    it.essai = null;
    oublier(it.jobId);
    it.jobId = null;
    const rang = images.indexOf(it);
    images.splice(rang, 1);
    it.el.remove();
    if (vue === it) vue = images[rang] || images[rang - 1] || null;
    dessiner();
  }

  function etat(it, state, message, part) {
    Object.assign(it, { state, message, part });
    dessiner();
  }

  function dessiner() {
    $(`#liste-${nom}`).hidden = !images.length;
    $(`#count-${nom}`).textContent = images.length;
    $(`#zip-${nom}`).disabled = zipEnCours || !images.some((i) => i.state === "done");
    for (const i of images) {
      i.el.className = `row detour-ligne ${i.state || ""}`;
      i.el.querySelector(".label").textContent = i.message + (i.part == null ? "" : ` ${Math.round(i.part * 100)} %`);
      i.el.querySelector(".voir").setAttribute("aria-pressed", i === vue);
    }
    const it = vue;
    if (!it) return;
    const fini = it.state === "done", occupe = ["attente", "working"].includes(it.state), bloc = panneau.querySelector(".detour-etat");
    panneau.querySelector(".detour-nom").textContent = it.file.name;
    bloc.hidden = fini;
    bloc.classList.toggle("error", it.state === "error");
    if (bloc.firstElementChild.textContent !== it.message) bloc.firstElementChild.textContent = it.message;   // relu seulement s'il change
    bloc.querySelector(".bar").hidden = !occupe;
    bloc.querySelector(".bar").classList.toggle("sans-fin", it.part == null);
    bloc.querySelector(".bar b").style.width = it.part == null ? "" : `${it.part * 100}%`;
    const relancable = it.file instanceof Blob;   // faux pour une image retrouvée en rouvrant Fily : le navigateur ne l'a plus
    bloc.querySelector("button").hidden = it.state !== "error" || !relancable;
    panneau.querySelector(".detour-vue").hidden = !fini;
    const lien = panneau.querySelector("a");
    lien.hidden = !fini;
    page.montrer?.(panneau, it, occupe, relancable);
    if (!fini || comparer.dataset.id === it.jobId) return;   // déjà affichée : la séparation reste où elle est
    comparer.dataset.id = it.jobId;
    lien.href = `/api/download/${it.jobId}`;
    lien.setAttribute("download", it.job.name);
    comparer.hidden = panneau.querySelector(".legende").hidden = !page.apercu(it.job);
    if (comparer.hidden) return;
    comparer.classList.toggle("blanc", page.blanc(it));
    for (const cote of ["avant", "apres"]) comparer.querySelector(`.${cote}`).src = `/api/apercu/${it.jobId}/${cote}`;
    separer(50);
  }

  function separer(valeur) {
    const curseur = comparer.querySelector("input");
    curseur.value = valeur;
    curseur.setAttribute("aria-valuetext", `${Math.round(valeur)} % avant`);
    comparer.style.setProperty("--part", `${valeur}%`);
  }

  const deposer = (files) => { for (const file of files) lancer(ligne(file)); };
  comparer.querySelector("input").oninput = (e) => separer(e.target.value);
  panneau.querySelector(".detour-etat button").onclick = () => lancer(vue);
  $(`#picker-${nom}`).onchange = (e) => { deposer([...e.target.files]); e.target.value = ""; };
  $(`#clear-${nom}`).onclick = () => [...images].forEach(retirer);
  $(`#zip-${nom}`).onclick = (e) => zipper(e.currentTarget, images.filter((i) => i.state === "done").map((i) => i.jobId));
  const a = { images, deposer, lancer, retirer, dessiner, vue: () => vue,
    reprendre: (t, champs) => suivre(ligne({ name: t.source }, champs), t.id, t.debut * 1000) };
  ateliers.push(a);
  return a;
}
